"""
Configuration — Remplissez toutes les valeurs avant de lancer les bots.
"""
import os


class Config:
    # ── Bot principal ──────────────────────────────────────────────────────────
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "8704129624:AAFlZVDveLmX6Mag2s-u84aptJzx52q-vRg")

    # ── Bot d'enrôlement (accès) ───────────────────────────────────────────────
    # Créez un 2ème bot via @BotFather et collez son token ici
    ENROLL_BOT_TOKEN: str = os.getenv("ENROLL_BOT_TOKEN", "8672249926:AAGXjihtzyns9Bjr7LvmK0E77JPxvdas9kg")

    # Username du bot d'enrôlement (sans @) — affiché aux agents non autorisés
    ENROLL_BOT_USERNAME: str = os.getenv("ENROLL_BOT_USERNAME", "demandaccess_bot")

    # ── Admin ──────────────────────────────────────────────────────────────────
    # Votre propre user_id Telegram (obtenez-le via @userinfobot)
    ADMIN_ID: int = int(os.getenv("ADMIN_ID", "6697672368"))

    # ── HeroSMS ────────────────────────────────────────────────────────────────
    HEROSMS_API_KEY: str = os.getenv("HEROSMS_API_KEY", "3eb39A7b896e6822Ad17dc78fdfe877A")

    # Service Instagram/Threads
    SERVICE: str = os.getenv("HEROSMS_SERVICE", "ig")

    # France uniquement
    COUNTRY: str = os.getenv("HEROSMS_COUNTRY", "78")

    # Prix moyen numéro France Instagram (pour affichage du solde)
    PRICE_PER_NUMBER: float = float(os.getenv("PRICE_PER_NUMBER", "0.0942"))
