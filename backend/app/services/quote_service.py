"""
Quote upload and management service.
Handles the multi-step upload flow with country resolution and historical comparison.
"""
import logging
import uuid
from datetime import date, datetime
from typing import List, Optional, Dict, Any, Tuple

from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from fastapi import HTTPException, status

from ..models.quote import Quote
from ..models.upload_session import UploadSession
from ..models.vendor import Vendor
from ..models.country import Country
from ..models.use_case import UseCase
from ..schemas.quote import (
    ParsedRow, QuoteCreate, ConfirmUploadRequest, MissingCountryDecision
)
from .vendor_service import VendorService
from .country_service import CountryService
from .use_case_service import UseCaseService
from ..utils.excel_parser import parse_quotes_excel

logger = logging.getLogger(__name__)


def _total_cost(setup, monthly, mt, mo) -> float:
    return (
        float(setup or 0)
        + float(monthly or 0) * 12
        + 1_000_000 * float(mt or 0)
        + 1_000_000 * float(mo or 0)
    )


class QuoteService:

    # ─── Session helpers ──────────────────────────────────────────────────────

    @staticmethod
    def _get_session(db: Session, session_id: str) -> UploadSession:
        sess = db.query(UploadSession).filter(UploadSession.id == session_id).first()
        if not sess:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Upload session '{session_id}' not found.",
            )
        if sess.expires_at < datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail="Upload session has expired. Please re-upload the file.",
            )
        return sess

    # ─── Step 1: Parse & Create Session ──────────────────────────────────────

    @staticmethod
    def initiate_upload(
        db: Session, file_content: bytes
    ) -> Dict[str, Any]:
        """
        Parse Excel, detect vendor, identify country issues, create upload session.
        Returns session info the frontend uses to drive the resolution wizard.
        """
        raw_rows = parse_quotes_excel(file_content)

        # ── Vendor detection ──
        vendor_names_in_file = list(
            {r["vendor_name"] for r in raw_rows if r.get("vendor_name")}
        )
        detected_vendor = None
        if len(vendor_names_in_file) == 1:
            detected_vendor = VendorService.detect_vendor_from_name(
                db, vendor_names_in_file[0]
            )

        vendor_options = [
            {"id": v.id, "name": v.name, "code": v.code}
            for v in VendorService.get_all(db, active_only=True)
        ]

        # ── Country resolution ──
        country_issues: Dict[str, Any] = {}   # raw_name -> {suggestions, rows}
        resolved_rows: List[Dict] = []

        for row in raw_rows:
            raw_country = row.get("country_name") or ""
            if not raw_country:
                row["country_id"] = None
                row["country_resolved"] = False
                resolved_rows.append(row)
                continue

            country = CountryService.resolve_country_name(db, raw_country)
            if country:
                row["country_id"] = country.id
                row["country_resolved"] = True
            else:
                row["country_id"] = None
                row["country_resolved"] = False
                if raw_country not in country_issues:
                    suggestions = CountryService.get_suggestions(db, raw_country)
                    country_issues[raw_country] = {
                        "raw_name": raw_country,
                        "suggestions": [s.model_dump() for s in suggestions],
                    }
            resolved_rows.append(row)

        country_issues_list = list(country_issues.values())

        # ── Create session ──
        session_id = str(uuid.uuid4())
        session = UploadSession(
            id=session_id,
            raw_rows=resolved_rows,
            country_issues=country_issues_list,
            vendor_id=detected_vendor.id if detected_vendor else None,
            status="resolving_countries" if country_issues_list else "resolved",
        )
        db.add(session)
        db.commit()

        total_resolved = sum(1 for r in resolved_rows if r.get("country_resolved"))

        return {
            "session_id": session_id,
            "status": session.status,
            "total_rows": len(resolved_rows),
            "resolved_rows": total_resolved,
            "country_issues": country_issues_list,
            "missing_countries": [],
            "vendor_detected": (
                {"id": detected_vendor.id, "name": detected_vendor.name}
                if detected_vendor
                else None
            ),
            "vendor_options": vendor_options,
            "message": (
                f"File parsed. {len(country_issues_list)} country name(s) require resolution."
                if country_issues_list
                else "File parsed successfully. All countries resolved."
            ),
        }

    # ─── Step 2: Resolve Countries ────────────────────────────────────────────

    @staticmethod
    def resolve_countries(
        db: Session,
        session_id: str,
        resolutions: List[Dict],  # [{raw_name, country_id}]
        vendor_id: Optional[int],
    ) -> Dict[str, Any]:
        """
        Apply user-selected country resolutions to the session rows.
        Stores permanent aliases.
        After resolution, check for missing historical countries.
        """
        sess = QuoteService._get_session(db, session_id)

        # Build resolution map
        resolution_map: Dict[str, int] = {
            r["raw_name"]: r["country_id"] for r in resolutions
        }

        rows: List[Dict] = sess.raw_rows or []
        for row in rows:
            if not row.get("country_resolved"):
                raw_country = row.get("country_name") or ""
                if raw_country in resolution_map:
                    row["country_id"] = resolution_map[raw_country]
                    row["country_resolved"] = True

        # Persist aliases
        for raw_name, country_id in resolution_map.items():
            try:
                CountryService.add_alias(db, raw_name, country_id)
            except Exception:
                pass  # Already exists or other non-critical error

        # Set vendor on session if provided
        if vendor_id:
            sess.vendor_id = vendor_id
        effective_vendor_id = sess.vendor_id

        # ── Check for missing historical countries ──
        missing_countries = []
        if effective_vendor_id:
            missing_countries = QuoteService._find_missing_countries(
                db, effective_vendor_id, rows
            )

        sess.raw_rows = rows
        sess.missing_countries = missing_countries
        sess.status = "resolving_missing" if missing_countries else "resolved"
        db.commit()

        return {
            "session_id": session_id,
            "status": sess.status,
            "total_rows": len(rows),
            "resolved_rows": sum(1 for r in rows if r.get("country_resolved")),
            "country_issues": [],
            "missing_countries": missing_countries,
            "vendor_detected": None,
            "vendor_options": [],
            "message": (
                f"{len(missing_countries)} previously-quoted country/use-case combination(s) missing."
                if missing_countries
                else "All countries resolved. Ready to confirm upload."
            ),
        }

    # ─── Step 3: Confirm Upload ───────────────────────────────────────────────

    @staticmethod
    def confirm_upload(
        db: Session,
        session_id: str,
        missing_decisions: List[Dict],
    ) -> Dict[str, Any]:
        """
        Final step: save all quotes to the database.
        Handle missing-country decisions (carry forward or mark inactive).
        """
        sess = QuoteService._get_session(db, session_id)
        if sess.vendor_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Vendor not assigned to this session.",
            )

        rows: List[Dict] = sess.raw_rows or []

        # Validate all rows are resolved
        unresolved = [r for r in rows if not r.get("country_resolved")]
        if unresolved:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{len(unresolved)} rows still have unresolved country names.",
            )

        saved_count = 0
        skipped_count = 0

        try:
            # ── Save new quotes ──
            for row in rows:
                if not row.get("country_id") or not row.get("use_case"):
                    skipped_count += 1
                    continue

                use_case = UseCaseService.get_or_create(db, row["use_case"])
                quote_date_str = row.get("raw_date") or date.today().isoformat()
                quote_date = date.fromisoformat(quote_date_str)

                # Check for exact duplicate
                existing = (
                    db.query(Quote)
                    .filter(
                        Quote.vendor_id == sess.vendor_id,
                        Quote.country_id == row["country_id"],
                        Quote.use_case_id == use_case.id,
                        Quote.quote_date == quote_date,
                    )
                    .first()
                )
                if existing:
                    # Update existing quote
                    existing.setup_fee = row.get("setup_fee", 0)
                    existing.monthly_fee = row.get("monthly_fee", 0)
                    existing.mt_fee = row.get("mt_fee", 0)
                    existing.mo_fee = row.get("mo_fee", 0)
                    existing.remarks = row.get("remarks")
                    existing.active = True
                else:
                    quote = Quote(
                        vendor_id=sess.vendor_id,
                        country_id=row["country_id"],
                        use_case_id=use_case.id,
                        quote_date=quote_date,
                        setup_fee=row.get("setup_fee", 0),
                        monthly_fee=row.get("monthly_fee", 0),
                        mt_fee=row.get("mt_fee", 0),
                        mo_fee=row.get("mo_fee", 0),
                        remarks=row.get("remarks"),
                        active=True,
                    )
                    db.add(quote)
                saved_count += 1

            # ── Handle missing country decisions ──
            for decision in missing_decisions:
                if decision.get("carry_forward"):
                    # Do nothing – previous quotes remain active
                    pass
                else:
                    # Mark vendor inactive for this country/use-case combination
                    (
                        db.query(Quote)
                        .filter(
                            Quote.vendor_id == decision["vendor_id"],
                            Quote.country_id == decision["country_id"],
                            Quote.use_case_id == decision["use_case_id"],
                        )
                        .update({"active": False})
                    )

            sess.status = "completed"
            db.commit()

        except Exception as e:
            db.rollback()
            sess.status = "failed"
            sess.error_message = str(e)
            db.commit()
            logger.exception("Upload confirmation failed for session %s", session_id)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Upload failed: {e}",
            )

        return {
            "session_id": session_id,
            "status": "completed",
            "saved_quotes": saved_count,
            "skipped_rows": skipped_count,
            "message": f"Successfully saved {saved_count} quotes.",
        }

    # ─── Helpers ──────────────────────────────────────────────────────────────

    @staticmethod
    def _find_missing_countries(
        db: Session, vendor_id: int, new_rows: List[Dict]
    ) -> List[Dict[str, Any]]:
        """
        Find country/use-case combinations the vendor previously quoted for
        that are NOT present in the new upload.
        """
        # Get distinct country/use-case combos from latest active quotes
        from sqlalchemy import select, distinct

        previous_combos = (
            db.query(Quote.country_id, Quote.use_case_id)
            .filter(
                Quote.vendor_id == vendor_id,
                Quote.active == True,
            )
            .distinct()
            .all()
        )

        # Build set from new rows
        new_combos = set()
        for row in new_rows:
            if row.get("country_id") and row.get("use_case"):
                uc = UseCaseService.get_by_name(db, row["use_case"])
                if uc:
                    new_combos.add((row["country_id"], uc.id))

        missing = []
        for country_id, use_case_id in previous_combos:
            if (country_id, use_case_id) not in new_combos:
                country = CountryService.get_by_id(db, country_id)
                use_case = UseCaseService.get_by_id(db, use_case_id)
                missing.append(
                    {
                        "vendor_id": vendor_id,
                        "country_id": country_id,
                        "use_case_id": use_case_id,
                        "country_name": country.normalized_name,
                        "use_case_name": use_case.name,
                    }
                )
        return missing

    @staticmethod
    def get_quotes(
        db: Session,
        vendor_id: Optional[int] = None,
        country_id: Optional[int] = None,
        use_case_id: Optional[int] = None,
        active_only: bool = True,
    ) -> List[Quote]:
        q = db.query(Quote)
        if vendor_id:
            q = q.filter(Quote.vendor_id == vendor_id)
        if country_id:
            q = q.filter(Quote.country_id == country_id)
        if use_case_id:
            q = q.filter(Quote.use_case_id == use_case_id)
        if active_only:
            q = q.filter(Quote.active == True)
        return q.order_by(desc(Quote.quote_date)).all()

    @staticmethod
    def get_latest_quote(
        db: Session, vendor_id: int, country_id: int, use_case_id: int
    ) -> Optional[Quote]:
        return (
            db.query(Quote)
            .filter(
                Quote.vendor_id == vendor_id,
                Quote.country_id == country_id,
                Quote.use_case_id == use_case_id,
                Quote.active == True,
            )
            .order_by(desc(Quote.quote_date))
            .first()
        )

    @staticmethod
    def get_session_status(db: Session, session_id: str) -> Dict[str, Any]:
        sess = QuoteService._get_session(db, session_id)
        return {
            "session_id": sess.id,
            "status": sess.status,
            "vendor_id": sess.vendor_id,
            "country_issues": sess.country_issues or [],
            "missing_countries": sess.missing_countries or [],
            "total_rows": len(sess.raw_rows or []),
            "resolved_rows": sum(
                1 for r in (sess.raw_rows or []) if r.get("country_resolved")
            ),
            "error_message": sess.error_message,
        }
