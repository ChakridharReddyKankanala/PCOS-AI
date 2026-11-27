import os
import tempfile
import unittest
from unittest.mock import patch

from fastapi import HTTPException

from app.api.auth import login, refresh, register
from app.api.reports import download_report
from app.db.mongo import MockDB
from app.schemas.auth import LoginRequest, RefreshRequest, RegisterRequest


class AuthAndReportsTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.db = MockDB()

    async def test_register_and_login_with_password_only(self):
        with patch("app.api.auth.get_db", return_value=self.db):
            reg = await register(
                RegisterRequest(
                    email="alice@example.com",
                    password="password123",
                    full_name="Alice Example",
                    role="patient",
                )
            )
            self.assertIn("access_token", reg)
            self.assertIn("refresh_token", reg)
            self.assertEqual(reg["role"], "patient")
            self.assertEqual(reg["full_name"], "Alice Example")

            logged_in = await login(
                LoginRequest(email="alice@example.com", password="password123")
            )
            self.assertIn("access_token", logged_in)
            self.assertIn("refresh_token", logged_in)
            self.assertEqual(logged_in["user_id"], reg["user_id"])

            with self.assertRaises(HTTPException) as bad_pw:
                await login(LoginRequest(email="alice@example.com", password="wrongpassword"))
            self.assertEqual(bad_pw.exception.status_code, 401)

            refreshed = await refresh(RefreshRequest(refresh_token=logged_in["refresh_token"]))
            self.assertIn("access_token", refreshed)

    async def test_direct_report_download_without_otp(self):
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(b"%PDF-1.4 test")
            pdf_path = tmp.name

        try:
            await self.db.reports.insert_one({
                "_id": "report-1",
                "patient_id": "patient-1",
                "file_path": pdf_path,
            })
            with patch("app.api.reports.get_db", return_value=self.db):
                response = await download_report(
                    "report-1",
                    user={"user_id": "patient-1", "role": "patient"},
                )
                self.assertEqual(response.media_type, "application/pdf")
                self.assertEqual(response.path, pdf_path)

                with self.assertRaises(HTTPException) as other_patient:
                    await download_report(
                        "report-1",
                        user={"user_id": "patient-2", "role": "patient"},
                    )
                self.assertEqual(other_patient.exception.status_code, 404)
        finally:
            if os.path.exists(pdf_path):
                os.remove(pdf_path)


if __name__ == "__main__":
    unittest.main()
