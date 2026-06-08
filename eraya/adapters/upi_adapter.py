"""
UPI deep-link adapter — emergency micro-payments (no API key needed).

Generates a UPI intent URL that opens any installed UPI app on the user's phone.
Use case: pay for emergency ambulance or transport when no cash available.
"""
from __future__ import annotations

from urllib.parse import quote

from .base import BaseAdapter, AdapterResult


class UPIAdapter(BaseAdapter):
    """No API key, no HTTP call — pure URL generation."""

    async def payment_deeplink(
        self,
        payee_vpa: str,
        payee_name: str,
        amount: float,
        note: str = "Emergency assistance",
        currency: str = "INR",
    ) -> AdapterResult:
        # UPI deep-link spec: https://www.npci.org.in/PDF/npci/upi/circular-and-guidelines/UPI-Linking-Specs-ver-1.6.pdf
        link = (
            f"upi://pay?pa={quote(payee_vpa)}"
            f"&pn={quote(payee_name)}"
            f"&am={amount:.2f}"
            f"&cu={currency}"
            f"&tn={quote(note[:50])}"
        )
        return AdapterResult(
            success=True,
            data={"upi_link": link, "payee_vpa": payee_vpa, "amount": amount},
            mock=self.mock,
        )

    async def ambulance_payment_link(self, incident_id: str) -> AdapterResult:
        """Pre-built deep-link for 108 ambulance co-pay if applicable."""
        return await self.payment_deeplink(
            payee_vpa="ambulance108@nha",
            payee_name="NHA Emergency 108",
            amount=0.0,                     # 108 is free; link for voluntary donation
            note=f"Emergency case {incident_id[:8]}",
        )
