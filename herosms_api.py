"""
Client pour l'API HeroSMS
Adaptez les endpoints selon la documentation officielle de votre compte HeroSMS.
"""

import aiohttp
import re


class HeroSMSClient:
    BASE_URL = "https://hero-sms.com/stubs/handler_api.php"

    def __init__(self, api_key: str):
        self.api_key = api_key

    async def _get(self, params: dict) -> str:
        params["api_key"] = self.api_key
        async with aiohttp.ClientSession() as session:
            async with session.get(self.BASE_URL, params=params) as resp:
                return await resp.text()

    # ── Solde ──────────────────────────────────────────────────────────────────
    async def get_balance(self) -> float:
        """Retourne le solde du compte."""
        text = await self._get({"action": "getBalance"})
        # Réponse attendue : "ACCESS_BALANCE:12.50"
        if "ACCESS_BALANCE" in text:
            return float(text.split(":")[1])
        raise Exception(f"Erreur solde: {text}")

    # ── Obtenir un numéro ──────────────────────────────────────────────────────
    async def get_number(self, service: str, country: str = "0") -> dict:
        """
        Demande un numéro virtuel.
        Retourne {"id": ..., "number": ...}
        """
        text = await self._get({
            "action": "getNumber",
            "service": service,
            "country": country,
        })
        # Réponse attendue : "ACCESS_NUMBER:ID:PHONE"
        if text.startswith("ACCESS_NUMBER"):
            parts = text.split(":")
            return {"id": parts[1], "number": parts[2]}
        raise Exception(f"Erreur get_number: {text}")

    # ── Récupérer le SMS / OTP ─────────────────────────────────────────────────
    async def get_sms(self, rental_id: str) -> dict | None:
        """
        Récupère le SMS reçu pour un rental_id.
        Retourne {"code": ..., "message": ...} ou None si pas encore reçu.
        """
        text = await self._get({
            "action": "getStatus",
            "id": rental_id,
        })
        # Réponse attendue : "STATUS_OK:CODE" ou "STATUS_WAIT_CODE"
        if text.startswith("STATUS_OK"):
            # split max 2 fois car le message peut contenir des ':'
            parts = text.split(":", 2)
            code = parts[1] if len(parts) > 1 else "N/A"
            full_msg = parts[2] if len(parts) > 2 else code
            return {"code": code, "message": full_msg}
        if "STATUS_WAIT_CODE" in text or "STATUS_WAIT_RETRY" in text:
            return None  # Pas encore reçu
        raise Exception(f"Erreur get_sms: {text}")

    # ── Annuler / Libérer un numéro ────────────────────────────────────────────
    async def cancel_number(self, rental_id: str) -> bool:
        """Annule et libère un numéro."""
        text = await self._get({
            "action": "setStatus",
            "id": rental_id,
            "status": "8",  # 8 = annuler
        })
        if "ACCESS_CANCEL" in text:
            return True
        raise Exception(f"Erreur cancel_number: {text}")

    # ── Confirmer réception SMS ────────────────────────────────────────────────
    async def confirm_sms(self, rental_id: str) -> bool:
        """Confirme que le SMS a été reçu (status 6)."""
        text = await self._get({
            "action": "setStatus",
            "id": rental_id,
            "status": "6",
        })
        return "ACCESS_ACTIVATION" in text
