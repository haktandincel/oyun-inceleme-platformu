import html
import os
import smtplib
import ssl
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()


def mail_yapilandirildi_mi():
    return all(
        [
            os.getenv("MAIL_SERVER", "").strip(),
            os.getenv("MAIL_USERNAME", "").strip(),
            os.getenv("MAIL_PASSWORD", "").strip(),
        ]
    )


def _smtp_ayarlari():
    mail_server = os.getenv("MAIL_SERVER", "").strip()
    mail_port_ham = os.getenv("MAIL_PORT", "587").strip()
    mail_username = os.getenv("MAIL_USERNAME", "").strip()
    mail_password = os.getenv("MAIL_PASSWORD", "").strip()
    mail_sender = os.getenv("MAIL_SENDER", "").strip() or mail_username

    try:
        mail_port = int(mail_port_ham)
    except ValueError:
        mail_port = 587

    return mail_server, mail_port, mail_username, mail_password, mail_sender


def _smtp_ile_gonder(alici_email, konu, duz_metin, html_icerik, hata_mesaji):
    mail_server, mail_port, mail_username, mail_password, mail_sender = _smtp_ayarlari()

    if not all([mail_server, mail_username, mail_password]):
        return (
            False,
            "E-posta servisi yapılandırılmamış. Lütfen .env ayarlarını kontrol edin.",
        )

    mesaj = EmailMessage()
    mesaj["Subject"] = konu
    mesaj["From"] = mail_sender
    mesaj["To"] = alici_email
    mesaj.set_content(duz_metin)
    mesaj.add_alternative(html_icerik, subtype="html")

    ssl_context = ssl.create_default_context()
    try:
        if mail_port == 465:
            with smtplib.SMTP_SSL(
                mail_server, mail_port, context=ssl_context, timeout=15
            ) as smtp:
                smtp.login(mail_username, mail_password)
                smtp.send_message(mesaj)
        else:
            with smtplib.SMTP(mail_server, mail_port, timeout=15) as smtp:
                smtp.ehlo()
                smtp.starttls(context=ssl_context)
                smtp.ehlo()
                smtp.login(mail_username, mail_password)
                smtp.send_message(mesaj)
        return True, None
    except (smtplib.SMTPException, OSError):
        return False, hata_mesaji


def dogrulama_maili_gonder(alici_email, ad, dogrulama_kodu, dogrulama_linki):
    guvenli_ad = html.escape(ad or "Oyuncu")
    guvenli_kod = html.escape(dogrulama_kodu)
    guvenli_link = html.escape(dogrulama_linki, quote=True)

    duz_metin = (
        f"Merhaba {ad},\n\n"
        "Oyun İnceleme Platformu hesabınızı tamamlamak için doğrulama kodunuz:\n\n"
        f"    {dogrulama_kodu}\n\n"
        "Bu kod 15 dakika boyunca geçerlidir.\n"
        "Dilerseniz aşağıdaki bağlantıya tıklayarak hesabınızı tek tıkla doğrulayabilirsiniz:\n"
        f"{dogrulama_linki}\n\n"
        "Bu işlemi siz başlatmadıysanız bu e-postayı dikkate almayabilirsiniz.\n"
    )

    html_icerik = f"""\
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <title>E-posta Doğrulama</title>
</head>
<body style="margin:0;padding:24px;background-color:#0e1217;font-family:Inter,Arial,sans-serif;color:#f1f5f9;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:520px;margin:0 auto;background-color:#161c24;border:1px solid #263040;border-radius:14px;overflow:hidden;">
        <tr>
            <td style="padding:32px 28px;">
                <h1 style="margin:0 0 12px 0;font-size:22px;color:#f8fafc;">Hesabını Doğrula</h1>
                <p style="margin:0 0 20px 0;font-size:14px;line-height:1.6;color:#cbd5e1;">
                    Merhaba <strong>{guvenli_ad}</strong>, Oyun İnceleme Platformu'na hoş geldin!
                    Kaydını tamamlamak için aşağıdaki 6 haneli doğrulama kodunu ekrana girebilirsin:
                </p>
                <div style="text-align:center;margin:24px 0;padding:18px;background-color:#0e1217;border:1px solid #2d3746;border-radius:10px;">
                    <span style="font-size:32px;font-weight:700;letter-spacing:8px;color:#22d452;font-family:Consolas,monospace;">
                        {guvenli_kod}
                    </span>
                </div>
                <p style="margin:0 0 20px 0;font-size:13px;line-height:1.6;color:#8b949e;text-align:center;">
                    Kod <strong>15 dakika</strong> boyunca geçerlidir.
                </p>
                <div style="text-align:center;margin:24px 0;">
                    <a href="{guvenli_link}" style="display:inline-block;padding:12px 24px;background-color:#22d452;color:#08120a;text-decoration:none;font-weight:700;font-size:14px;border-radius:9px;">
                        Tek Tıkla Doğrula
                    </a>
                </div>
                <p style="margin:20px 0 0 0;font-size:12px;line-height:1.5;color:#6e7681;border-top:1px solid #222933;padding-top:16px;">
                    Bu kayıt işlemini siz başlatmadıysanız bu e-postayı güvenle silebilirsiniz.
                </p>
            </td>
        </tr>
    </table>
</body>
</html>
"""

    return _smtp_ile_gonder(
        alici_email,
        "E-posta Doğrulama Kodunuz - Oyun İnceleme Platformu",
        duz_metin,
        html_icerik,
        "Doğrulama e-postası gönderilemedi. Lütfen e-posta adresinizi kontrol edip tekrar deneyin.",
    )


def sifre_sifirlama_maili_gonder(alici_email, ad, sifirlama_kodu, sifirlama_linki):
    guvenli_ad = html.escape(ad or "Oyuncu")
    guvenli_kod = html.escape(sifirlama_kodu)
    guvenli_link = html.escape(sifirlama_linki, quote=True)

    duz_metin = (
        f"Merhaba {ad},\n\n"
        "Oyun İnceleme Platformu hesabınız için şifre sıfırlama talebi aldık.\n"
        "Şifrenizi sıfırlamak için 6 haneli kodunuz:\n\n"
        f"    {sifirlama_kodu}\n\n"
        "Bu kod 15 dakika boyunca geçerlidir.\n"
        "Dilerseniz aşağıdaki bağlantıya tıklayarak yeni şifrenizi doğrudan belirleyebilirsiniz:\n"
        f"{sifirlama_linki}\n\n"
        "Bu talebi siz oluşturmadıysanız şifreniz değişmeyecektir, bu e-postayı güvenle silebilirsiniz.\n"
    )

    html_icerik = f"""\
<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <title>Şifre Sıfırlama</title>
</head>
<body style="margin:0;padding:24px;background-color:#0e1217;font-family:Inter,Arial,sans-serif;color:#f1f5f9;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:520px;margin:0 auto;background-color:#161c24;border:1px solid #263040;border-radius:14px;overflow:hidden;">
        <tr>
            <td style="padding:32px 28px;">
                <h1 style="margin:0 0 12px 0;font-size:22px;color:#f8fafc;">Şifreni Sıfırla</h1>
                <p style="margin:0 0 20px 0;font-size:14px;line-height:1.6;color:#cbd5e1;">
                    Merhaba <strong>{guvenli_ad}</strong>, hesabın için bir şifre sıfırlama talebi aldık.
                    Yeni şifreni belirlemek için aşağıdaki 6 haneli kodu ekrana girebilirsin:
                </p>
                <div style="text-align:center;margin:24px 0;padding:18px;background-color:#0e1217;border:1px solid #2d3746;border-radius:10px;">
                    <span style="font-size:32px;font-weight:700;letter-spacing:8px;color:#22d452;font-family:Consolas,monospace;">
                        {guvenli_kod}
                    </span>
                </div>
                <p style="margin:0 0 20px 0;font-size:13px;line-height:1.6;color:#8b949e;text-align:center;">
                    Kod ve bağlantı <strong>15 dakika</strong> boyunca geçerlidir.
                </p>
                <div style="text-align:center;margin:24px 0;">
                    <a href="{guvenli_link}" style="display:inline-block;padding:12px 24px;background-color:#22d452;color:#08120a;text-decoration:none;font-weight:700;font-size:14px;border-radius:9px;">
                        Şifremi Sıfırla
                    </a>
                </div>
                <p style="margin:20px 0 0 0;font-size:12px;line-height:1.5;color:#6e7681;border-top:1px solid #222933;padding-top:16px;">
                    Bu talebi siz oluşturmadıysanız şifreniz değişmeyecektir, bu e-postayı güvenle silebilirsiniz.
                </p>
            </td>
        </tr>
    </table>
</body>
</html>
"""

    return _smtp_ile_gonder(
        alici_email,
        "Şifre Sıfırlama Talebi - Oyun İnceleme Platformu",
        duz_metin,
        html_icerik,
        "Şifre sıfırlama e-postası gönderilemedi. Lütfen daha sonra tekrar deneyin.",
    )
