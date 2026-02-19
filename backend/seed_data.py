"""
Seed script — run once to populate reference data.
Usage: python seed_data.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from datetime import date
from app.database import SessionLocal, engine, Base
from app.models import Vendor, Country, CountryAlias, UseCase, Quote


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # ── Vendors ──────────────────────────────────────────────────────────
        vendors_data = [
            {"name": "Twilio", "code": "TWL", "priority": 1},
            {"name": "Vonage", "code": "VNG", "priority": 2},
            {"name": "Sinch", "code": "SNC", "priority": 3},
            {"name": "MessageBird", "code": "MBD", "priority": 4},
            {"name": "Infobip", "code": "INF", "priority": 5},
        ]
        vendor_objs = {}
        for vd in vendors_data:
            existing = db.query(Vendor).filter(Vendor.code == vd["code"]).first()
            if not existing:
                v = Vendor(**vd, active=True)
                db.add(v)
                db.flush()
                vendor_objs[vd["code"]] = v
                print(f"  + Vendor: {vd['name']}")
            else:
                vendor_objs[vd["code"]] = existing

        # ── Countries ────────────────────────────────────────────────────────
        countries_data = [
            "United States", "United Kingdom", "Germany", "France",
            "Singapore", "Australia", "India", "Brazil", "Canada", "Japan",
            "Netherlands", "Sweden", "Norway", "Denmark", "Finland",
        ]
        country_objs = {}
        for cname in countries_data:
            existing = db.query(Country).filter(
                Country.normalized_name == cname
            ).first()
            if not existing:
                c = Country(normalized_name=cname)
                db.add(c)
                db.flush()
                country_objs[cname] = c
                print(f"  + Country: {cname}")
            else:
                country_objs[cname] = existing

        # ── Country Aliases ───────────────────────────────────────────────────
        aliases_data = [
            ("US", "United States"),
            ("USA", "United States"),
            ("U.S.A.", "United States"),
            ("UK", "United Kingdom"),
            ("GB", "United Kingdom"),
            ("Britain", "United Kingdom"),
            ("DE", "Germany"),
            ("FR", "France"),
            ("SG", "Singapore"),
            ("AU", "Australia"),
            ("IN", "India"),
            ("BR", "Brazil"),
            ("CA", "Canada"),
            ("JP", "Japan"),
        ]
        for alias, canonical in aliases_data:
            country = country_objs.get(canonical)
            if country:
                existing = db.query(CountryAlias).filter(
                    CountryAlias.alias_name == alias.lower()
                ).first()
                if not existing:
                    db.add(CountryAlias(alias_name=alias.lower(), country_id=country.id))
                    print(f"  + Alias: {alias} -> {canonical}")

        # ── Use Cases ─────────────────────────────────────────────────────────
        use_cases_data = [
            "SMS OTP", "SMS Marketing", "Voice OTP", "Voice IVR",
            "WhatsApp Business", "RCS Messaging", "Email Transactional",
            "Push Notifications",
        ]
        uc_objs = {}
        for ucname in use_cases_data:
            existing = db.query(UseCase).filter(UseCase.name == ucname).first()
            if not existing:
                uc = UseCase(name=ucname)
                db.add(uc)
                db.flush()
                uc_objs[ucname] = uc
                print(f"  + UseCase: {ucname}")
            else:
                uc_objs[ucname] = existing

        db.commit()

        # ── Sample Quotes ─────────────────────────────────────────────────────
        sample_quotes = [
            # Twilio – US – SMS OTP
            {
                "vendor": "TWL", "country": "United States", "use_case": "SMS OTP",
                "quote_date": date(2025, 1, 15),
                "setup_fee": 0, "monthly_fee": 100, "mt_fee": 0.0075, "mo_fee": 0,
                "remarks": "Volume pricing tier 1",
            },
            # Vonage – US – SMS OTP
            {
                "vendor": "VNG", "country": "United States", "use_case": "SMS OTP",
                "quote_date": date(2025, 1, 20),
                "setup_fee": 500, "monthly_fee": 80, "mt_fee": 0.0070, "mo_fee": 0,
                "remarks": "",
            },
            # Sinch – US – SMS OTP
            {
                "vendor": "SNC", "country": "United States", "use_case": "SMS OTP",
                "quote_date": date(2025, 1, 18),
                "setup_fee": 0, "monthly_fee": 120, "mt_fee": 0.0068, "mo_fee": 0,
                "remarks": "Best effort SLA",
            },
            # Twilio – UK – SMS Marketing
            {
                "vendor": "TWL", "country": "United Kingdom", "use_case": "SMS Marketing",
                "quote_date": date(2025, 1, 15),
                "setup_fee": 1000, "monthly_fee": 200, "mt_fee": 0.0350, "mo_fee": 0,
                "remarks": "",
            },
            # Vonage – UK – SMS Marketing
            {
                "vendor": "VNG", "country": "United Kingdom", "use_case": "SMS Marketing",
                "quote_date": date(2025, 1, 20),
                "setup_fee": 500, "monthly_fee": 250, "mt_fee": 0.0300, "mo_fee": 0,
                "remarks": "GDPR compliant",
            },
            # Infobip – Singapore – WhatsApp Business
            {
                "vendor": "INF", "country": "Singapore", "use_case": "WhatsApp Business",
                "quote_date": date(2025, 2, 1),
                "setup_fee": 2000, "monthly_fee": 500, "mt_fee": 0.0500, "mo_fee": 0.0200,
                "remarks": "Includes sandbox env",
            },
            # MessageBird – Singapore – WhatsApp Business
            {
                "vendor": "MBD", "country": "Singapore", "use_case": "WhatsApp Business",
                "quote_date": date(2025, 2, 3),
                "setup_fee": 1500, "monthly_fee": 450, "mt_fee": 0.0480, "mo_fee": 0.0180,
                "remarks": "",
            },
        ]

        db.commit()

        for sq in sample_quotes:
            v = vendor_objs.get(sq["vendor"])
            c = country_objs.get(sq["country"])
            uc = uc_objs.get(sq["use_case"])
            if not (v and c and uc):
                continue
            existing = (
                db.query(Quote)
                .filter(
                    Quote.vendor_id == v.id,
                    Quote.country_id == c.id,
                    Quote.use_case_id == uc.id,
                    Quote.quote_date == sq["quote_date"],
                )
                .first()
            )
            if not existing:
                q = Quote(
                    vendor_id=v.id,
                    country_id=c.id,
                    use_case_id=uc.id,
                    quote_date=sq["quote_date"],
                    setup_fee=sq["setup_fee"],
                    monthly_fee=sq["monthly_fee"],
                    mt_fee=sq["mt_fee"],
                    mo_fee=sq["mo_fee"],
                    remarks=sq.get("remarks", ""),
                    active=True,
                )
                db.add(q)
                print(f"  + Quote: {sq['vendor']} / {sq['country']} / {sq['use_case']}")

        db.commit()
        print("\nSeed complete!")

    except Exception as e:
        db.rollback()
        print(f"Seed failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    print("Seeding database...")
    seed()
