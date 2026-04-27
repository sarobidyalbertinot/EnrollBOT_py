"""
Bot d'enrôlement — Gestion des accès au bot principal
Les agents font /start ici pour demander l'accès.
L'admin approuve ou refuse directement depuis ce bot.
"""

import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, ContextTypes,
)
import user_manager as um
from config import Config

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# ─── Helpers HTML ─────────────────────────────────────────────────────────────
def b(text): return f"<b>{text}</b>"
def code(text): return f"<code>{text}</code>"
def i(text): return f"<i>{text}</i>"
def esc(text): return str(text).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

def is_admin(uid): return uid == Config.ADMIN_ID

# ─── Menu admin ───────────────────────────────────────────────────────────────
def build_admin_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⏳ Demandes en attente", callback_data="adm_pending")],
        [InlineKeyboardButton("✅ Utilisateurs autorisés", callback_data="adm_authorized")],
        [InlineKeyboardButton("🚫 Utilisateurs bannis", callback_data="adm_banned")],
    ])

# ─── /start ───────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    username = update.effective_user.username or ""
    first_name = update.effective_user.first_name or ""

    # Admin → menu de gestion
    if is_admin(uid):
        await update.message.reply_text(
            f"🔐 {b('Panel Admin — Gestion des accès')}\n\n"
            f"Gérez les demandes d'accès au bot principal.",
            parse_mode="HTML",
            reply_markup=build_admin_menu()
        )
        return

    # Déjà banni
    if um.is_banned(uid):
        await update.message.reply_text(
            "🚫 Vous avez été banni. Contactez l'administrateur."
        )
        return

    # Déjà autorisé
    if um.is_authorized(uid):
        await update.message.reply_text(
            f"✅ {b('Vous avez déjà accès au bot principal !')}\n\n"
            f"Rendez-vous sur le bot principal pour utiliser vos numéros 🇫🇷",
            parse_mode="HTML"
        )
        return

    # Déjà en attente
    if um.is_pending(uid):
        await update.message.reply_text(
            f"⏳ {b('Votre demande est déjà en cours.')}\n\n"
            f"Patientez, l'administrateur va examiner votre demande.",
            parse_mode="HTML"
        )
        return

    # Nouvelle demande
    um.add_pending(uid, username, first_name)

    name = esc(first_name)
    uname = f"@{esc(username)}" if username else i("(pas de username)")

    # Notifier l'admin
    await context.bot.send_message(
        chat_id=Config.ADMIN_ID,
        text=(
            f"📥 {b('Nouvelle demande d\'accès')}\n\n"
            f"👤 Nom : {b(name)}\n"
            f"🔗 Username : {uname}\n"
            f"🆔 ID Telegram : {code(str(uid))}\n\n"
            f"Accorder l'accès au bot principal ?"
        ),
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("✅ Approuver", callback_data=f"approve_{uid}"),
            InlineKeyboardButton("❌ Refuser", callback_data=f"reject_{uid}"),
            InlineKeyboardButton("🚫 Bannir", callback_data=f"ban_{uid}"),
        ]])
    )

    await update.message.reply_text(
        f"📨 {b('Demande d\'accès envoyée !')}\n\n"
        f"L'administrateur va examiner votre demande.\n"
        f"Vous serez notifié dès qu'une décision sera prise. ⏳",
        parse_mode="HTML"
    )

# ─── Boutons ──────────────────────────────────────────────────────────────────
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id

    if not is_admin(uid):
        await query.edit_message_text("⛔ Accès non autorisé.")
        return

    data = query.data

    # ── Approuver ──
    if data.startswith("approve_"):
        target = int(data.split("_")[1])
        user = um.approve_user(target)
        if user:
            name = esc(user.get("first_name", "Inconnu"))
            uname = f"@{esc(user['username'])}" if user.get("username") else i("(pas de username)")
            await query.edit_message_text(
                f"✅ {b(name)} ({uname}) a été {b('approuvé')} !\n"
                f"🆔 {code(str(target))} — Accès accordé au bot principal.",
                parse_mode="HTML"
            )
            # Notifier l'agent
            try:
                await context.bot.send_message(
                    chat_id=target,
                    text=(
                        f"🎉 {b('Accès accordé !')}\n\n"
                        f"✅ L'administrateur a approuvé votre demande.\n"
                        f"Vous pouvez maintenant utiliser le bot principal 🇫🇷"
                    ),
                    parse_mode="HTML"
                )
            except Exception as e:
                logger.warning(f"Impossible de notifier {target}: {e}")
        else:
            await query.edit_message_text("⚠️ Demande introuvable (déjà traitée ?).")

    # ── Refuser ──
    elif data.startswith("reject_"):
        target = int(data.split("_")[1])
        user = um.reject_user(target)
        if user:
            name = esc(user.get("first_name", "Inconnu"))
            await query.edit_message_text(
                f"❌ Demande de {b(name)} ({code(str(target))}) refusée.",
                parse_mode="HTML"
            )
            try:
                await context.bot.send_message(
                    chat_id=target,
                    text=(
                        f"❌ {b('Demande refusée')}\n\n"
                        f"L'administrateur n'a pas accordé l'accès.\n"
                        f"Contactez-le directement si vous pensez que c'est une erreur."
                    ),
                    parse_mode="HTML"
                )
            except Exception as e:
                logger.warning(f"Impossible de notifier {target}: {e}")
        else:
            await query.edit_message_text("⚠️ Demande introuvable.")

    # ── Bannir ──
    elif data.startswith("ban_"):
        target = int(data.split("_")[1])
        user = um.ban_user(target)
        name = esc(user.get("first_name", "Inconnu")) if user else "Inconnu"
        await query.edit_message_text(
            f"🚫 {b(name)} ({code(str(target))}) a été {b('banni')}.",
            parse_mode="HTML"
        )

    # ── Débannir ──
    elif data.startswith("unban_"):
        target = int(data.split("_")[1])
        user = um.unban_user(target)
        if user:
            name = esc(user.get("first_name", "Inconnu"))
            await query.edit_message_text(
                f"✅ {b(name)} ({code(str(target))}) a été {b('débanni')}.",
                parse_mode="HTML"
            )
        else:
            await query.edit_message_text("⚠️ Utilisateur introuvable dans les bannis.")

    # ── Retirer accès ──
    elif data.startswith("remove_"):
        target = int(data.split("_")[1])
        user = um.remove_user(target)
        if user:
            name = esc(user.get("first_name", "Inconnu"))
            await query.edit_message_text(
                f"🔚 Accès de {b(name)} ({code(str(target))}) {b('retiré')}.",
                parse_mode="HTML"
            )
            try:
                await context.bot.send_message(
                    chat_id=target,
                    text=(
                        f"🔚 {b('Accès retiré')}\n\n"
                        f"Votre accès au bot principal a été révoqué par l'administrateur."
                    ),
                    parse_mode="HTML"
                )
            except Exception as e:
                logger.warning(f"Impossible de notifier {target}: {e}")
        else:
            await query.edit_message_text("⚠️ Utilisateur introuvable.")

    # ── Liste demandes en attente ──
    elif data == "adm_pending":
        await show_pending(query)

    # ── Liste utilisateurs autorisés ──
    elif data == "adm_authorized":
        await show_authorized(query)

    # ── Liste bannis ──
    elif data == "adm_banned":
        await show_banned(query)

    # ── Retour menu admin ──
    elif data == "adm_menu":
        await query.edit_message_text(
            f"🔐 {b('Panel Admin — Gestion des accès')}",
            parse_mode="HTML",
            reply_markup=build_admin_menu()
        )

# ─── Afficher demandes en attente ─────────────────────────────────────────────
async def show_pending(query):
    users = um.get_all_users()["pending"]
    kb_back = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Retour", callback_data="adm_menu")]])
    if not users:
        await query.edit_message_text("⏳ Aucune demande en attente.", reply_markup=kb_back)
        return
    text = f"⏳ {b('Demandes en attente')} ({len(users)})\n\n"
    buttons = []
    for sid, u in users.items():
        name = esc(u.get("first_name", "Inconnu"))
        uname = f"@{esc(u['username'])}" if u.get("username") else "(pas de username)"
        text += f"👤 {b(name)} — {uname}\n🆔 {code(sid)} | 🕐 {u.get('requested_at','')}\n\n"
        buttons.append([
            InlineKeyboardButton(f"✅ {u.get('first_name','')}", callback_data=f"approve_{sid}"),
            InlineKeyboardButton("❌ Refuser", callback_data=f"reject_{sid}"),
            InlineKeyboardButton("🚫 Bannir", callback_data=f"ban_{sid}"),
        ])
    buttons.append([InlineKeyboardButton("🔙 Retour", callback_data="adm_menu")])
    await query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(buttons))

# ─── Afficher utilisateurs autorisés ─────────────────────────────────────────
async def show_authorized(query):
    users = um.get_all_users()["authorized"]
    kb_back = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Retour", callback_data="adm_menu")]])
    if not users:
        await query.edit_message_text("✅ Aucun utilisateur autorisé.", reply_markup=kb_back)
        return
    text = f"✅ {b('Utilisateurs autorisés')} ({len(users)})\n\n"
    buttons = []
    for sid, u in users.items():
        name = esc(u.get("first_name", "Inconnu"))
        uname = f"@{esc(u['username'])}" if u.get("username") else "(pas de username)"
        text += f"👤 {b(name)} — {uname}\n🆔 {code(sid)} | ✅ {u.get('approved_at','')}\n\n"
        buttons.append([
            InlineKeyboardButton(f"🔚 Retirer {u.get('first_name','')}", callback_data=f"remove_{sid}"),
            InlineKeyboardButton("🚫 Bannir", callback_data=f"ban_{sid}"),
        ])
    buttons.append([InlineKeyboardButton("🔙 Retour", callback_data="adm_menu")])
    await query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(buttons))

# ─── Afficher bannis ──────────────────────────────────────────────────────────
async def show_banned(query):
    users = um.get_all_users()["banned"]
    kb_back = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Retour", callback_data="adm_menu")]])
    if not users:
        await query.edit_message_text("🚫 Aucun utilisateur banni.", reply_markup=kb_back)
        return
    text = f"🚫 {b('Utilisateurs bannis')} ({len(users)})\n\n"
    buttons = []
    for sid, u in users.items():
        name = esc(u.get("first_name", "Inconnu"))
        uname = f"@{esc(u['username'])}" if u.get("username") else "(pas de username)"
        text += f"👤 {b(name)} — {uname}\n🆔 {code(sid)} | 🚫 {u.get('banned_at','')}\n\n"
        buttons.append([
            InlineKeyboardButton(f"✅ Débannir {u.get('first_name','')}", callback_data=f"unban_{sid}"),
        ])
    buttons.append([InlineKeyboardButton("🔙 Retour", callback_data="adm_menu")])
    await query.edit_message_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(buttons))

# ─── Commandes admin ──────────────────────────────────────────────────────────
async def cmd_liste(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Commande /liste — Affiche tous les utilisateurs (admin uniquement)"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("⛔ Réservé à l'administrateur.")
        return
    users = um.get_all_users()
    nb_auth = len(users["authorized"])
    nb_pend = len(users["pending"])
    nb_ban = len(users["banned"])
    await update.message.reply_text(
        f"📊 {b('Résumé des accès')}\n\n"
        f"✅ Autorisés : {b(str(nb_auth))}\n"
        f"⏳ En attente : {b(str(nb_pend))}\n"
        f"🚫 Bannis : {b(str(nb_ban))}",
        parse_mode="HTML",
        reply_markup=build_admin_menu()
    )

# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    app = Application.builder().token(Config.ENROLL_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("liste", cmd_liste))
    app.add_handler(CallbackQueryHandler(button_handler))
    logger.info("🔐 Bot d'enrôlement démarré...")
    app.run_polling()

if __name__ == "__main__":
    main()
