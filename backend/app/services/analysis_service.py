"""
Analysis engine: selects best vendor per country/use-case combination
and generates cost comparison summaries.
"""
import logging
from typing import List, Dict, Any, Optional, Tuple
from decimal import Decimal

from sqlalchemy.orm import Session

from ..models.quote import Quote
from ..models.vendor import Vendor
from ..models.country import Country
from ..models.use_case import UseCase
from .vendor_service import VendorService
from .country_service import CountryService
from .use_case_service import UseCaseService
from .quote_service import QuoteService

logger = logging.getLogger(__name__)


def _total_cost(setup, monthly, mt, mo) -> float:
    return (
        float(setup or 0)
        + float(monthly or 0) * 12
        + 1_000_000 * float(mt or 0)
        + 1_000_000 * float(mo or 0)
    )


def _pct_diff(base: float, other: float) -> float:
    if base == 0:
        return 0.0
    return round((other - base) / base * 100, 2)


class AnalysisService:

    @staticmethod
    def run(
        db: Session,
        country_ids: List[int],
        use_case_ids: List[int],
        vendor_ids: List[int],
    ) -> Dict[str, Any]:
        """
        Run full analysis for the given selection.
        Returns per-country, per-use-case breakdown with selected vendors and comparisons.
        """
        # Load entities
        vendors: Dict[int, Vendor] = {
            v.id: v
            for v in db.query(Vendor).filter(Vendor.id.in_(vendor_ids)).all()
        }
        countries: Dict[int, Country] = {
            c.id: c
            for c in db.query(Country).filter(Country.id.in_(country_ids)).all()
        }
        use_cases: Dict[int, UseCase] = {
            uc.id: uc
            for uc in db.query(UseCase).filter(UseCase.id.in_(use_case_ids)).all()
        }

        results_by_country: List[Dict] = []

        for country_id in country_ids:
            country = countries.get(country_id)
            if not country:
                continue

            use_case_results: List[Dict] = []

            for uc_id in use_case_ids:
                uc = use_cases.get(uc_id)
                if not uc:
                    continue

                # ── Collect vendor quotes ──
                vendor_data: List[Dict] = []
                for vendor_id in vendor_ids:
                    vendor = vendors.get(vendor_id)
                    if not vendor:
                        continue

                    quote = QuoteService.get_latest_quote(db, vendor_id, country_id, uc_id)
                    if not quote:
                        continue

                    total = _total_cost(
                        quote.setup_fee,
                        quote.monthly_fee,
                        quote.mt_fee,
                        quote.mo_fee,
                    )

                    # Exclude if total cost = 0 (no real quote)
                    if total == 0:
                        continue

                    vendor_data.append(
                        {
                            "vendor_id": vendor_id,
                            "vendor_name": vendor.name,
                            "vendor_code": vendor.code,
                            "priority": vendor.priority,
                            "quote_id": quote.id,
                            "quote_date": quote.quote_date.isoformat(),
                            "setup_fee": float(quote.setup_fee),
                            "monthly_fee": float(quote.monthly_fee),
                            "mt_fee": float(quote.mt_fee),
                            "mo_fee": float(quote.mo_fee),
                            "total_annual_cost": round(total, 2),
                            "remarks": quote.remarks,
                        }
                    )

                if not vendor_data:
                    use_case_results.append(
                        {
                            "use_case_id": uc_id,
                            "use_case_name": uc.name,
                            "selected_vendor": None,
                            "vendors": [],
                            "comparison": [],
                            "message": "No quotes available for this combination.",
                        }
                    )
                    continue

                # ── Selection logic ──
                selected = AnalysisService._select_best_vendor(vendor_data)

                # ── Build comparison ──
                comparison = AnalysisService._build_comparison(vendor_data, selected)

                use_case_results.append(
                    {
                        "use_case_id": uc_id,
                        "use_case_name": uc.name,
                        "selected_vendor": selected,
                        "vendors": sorted(vendor_data, key=lambda x: x["total_annual_cost"]),
                        "comparison": comparison,
                    }
                )

            results_by_country.append(
                {
                    "country_id": country_id,
                    "country_name": country.normalized_name,
                    "use_cases": use_case_results,
                }
            )

        return {
            "countries": results_by_country,
            "meta": {
                "vendor_count": len(vendor_ids),
                "country_count": len(country_ids),
                "use_case_count": len(use_case_ids),
            },
        }

    @staticmethod
    def _select_best_vendor(vendor_data: List[Dict]) -> Optional[Dict]:
        """
        Selection rule:
          1. If priorities differ → lower number wins.
          2. If same priority → lower total cost wins.
        """
        if not vendor_data:
            return None

        sorted_vendors = sorted(
            vendor_data,
            key=lambda x: (x["priority"], x["total_annual_cost"]),
        )
        return sorted_vendors[0]

    @staticmethod
    def _build_comparison(
        vendor_data: List[Dict], selected: Optional[Dict]
    ) -> List[Dict]:
        """
        For each non-selected vendor, produce a comparison statement vs selected.
        """
        if not selected or len(vendor_data) <= 1:
            return []

        comparisons = []
        for vd in vendor_data:
            if vd["vendor_id"] == selected["vendor_id"]:
                continue
            diff_pct = _pct_diff(selected["total_annual_cost"], vd["total_annual_cost"])
            if diff_pct > 0:
                statement = (
                    f"{vd['vendor_name']} is costlier than "
                    f"{selected['vendor_name']} by {abs(diff_pct):.2f}%"
                )
            elif diff_pct < 0:
                statement = (
                    f"{vd['vendor_name']} is cheaper than "
                    f"{selected['vendor_name']} by {abs(diff_pct):.2f}%"
                )
            else:
                statement = (
                    f"{vd['vendor_name']} has the same cost as {selected['vendor_name']}"
                )
            comparisons.append(
                {
                    "vendor_id": vd["vendor_id"],
                    "vendor_name": vd["vendor_name"],
                    "vs_selected_pct": diff_pct,
                    "statement": statement,
                }
            )
        return comparisons

    @staticmethod
    def get_dashboard_stats(db: Session) -> Dict[str, Any]:
        from sqlalchemy import func
        vendor_count = db.query(Vendor).filter(Vendor.active == True).count()
        country_count = db.query(Country).count()
        use_case_count = db.query(UseCase).count()
        quote_count = db.query(Quote).filter(Quote.active == True).count()

        # Recent uploads (last 5 distinct dates)
        recent_dates = (
            db.query(Quote.quote_date)
            .filter(Quote.active == True)
            .distinct()
            .order_by(Quote.quote_date.desc())
            .limit(5)
            .all()
        )

        return {
            "active_vendors": vendor_count,
            "countries": country_count,
            "use_cases": use_case_count,
            "total_active_quotes": quote_count,
            "recent_quote_dates": [str(r[0]) for r in recent_dates],
        }
