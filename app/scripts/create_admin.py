"""Create (or promote) an admin user.

Usage:
    python -m app.scripts.create_admin --email admin@example.com --name "Admin"
The password is read interactively (or from the ADMIN_PASSWORD env var).
"""

import argparse
import asyncio
import getpass
import os
import sys

from pydantic import ValidationError

from app.core.database import AsyncSessionLocal, engine
from app.services.auth import service
from app.services.auth.schemas import UserRegister


async def main(email: str, full_name: str, password: str | None) -> int:
    async with AsyncSessionLocal() as db:
        existing = await service.get_by_email(db, email.strip().lower())
        if existing:
            existing.is_admin = True
            await db.commit()
            print(f"User {existing.email} promoted to admin.")
            return 0

        password = password or os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Password: ")
        try:
            data = UserRegister(email=email, password=password, full_name=full_name)
        except ValidationError as exc:
            print(exc, file=sys.stderr)
            return 1
        user = await service.register_user(db, data, is_admin=True)
        await db.commit()
        print(f"Admin {user.email} created.")
    await engine.dispose()
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", default="Administrator")
    args = parser.parse_args()
    sys.exit(asyncio.run(main(args.email, args.name, None)))
