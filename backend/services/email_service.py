import logging
import sib_api_v3_sdk
from sib_api_v3_sdk.rest import ApiException as BrevoApiException
import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parent.parent / '.env')

logger = logging.getLogger(__name__)

BREVO_API_KEY = os.environ.get('BREVO_API_KEY')
BREVO_SENDER_EMAIL = os.environ.get('BREVO_SENDER_EMAIL', 'noreply@thebalancenation.mx')
BREVO_SENDER_NAME = os.environ.get('BREVO_SENDER_NAME', 'The Balance Nation')

brevo_configuration = sib_api_v3_sdk.Configuration()
if BREVO_API_KEY:
    brevo_configuration.api_key['api-key'] = BREVO_API_KEY
brevo_api_client = sib_api_v3_sdk.ApiClient(brevo_configuration)
brevo_email_api = sib_api_v3_sdk.TransactionalEmailsApi(brevo_api_client)

LOGO_URL = "https://customer-assets.emergentagent.com/job_70acfec1-837c-406b-bc22-f1c9335896b0/artifacts/mcnxwkex_Variacio%CC%81n_Negro.png"

def _email_base_style():
    return """
    <style>
        body { font-family: 'Helvetica Neue', Arial, sans-serif; margin: 0; padding: 0; background: #f7f7f7; color: #1a1a2e; -webkit-font-smoothing: antialiased; }
        .wrapper { max-width: 600px; margin: 0 auto; padding: 40px 20px; }
        .card { background: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.06); }
        .logo-bar { padding: 32px 32px 0; text-align: center; }
        .divider { width: 40px; height: 2px; background: #1a1a2e; margin: 20px auto; }
        .content { padding: 0 32px 32px; }
        .content h2 { font-size: 22px; font-weight: 700; color: #1a1a2e; margin: 0 0 8px; line-height: 1.3; }
        .content .subtitle { font-size: 14px; color: #888; margin: 0 0 24px; }
        .content p { font-size: 15px; line-height: 1.7; color: #444; margin: 0 0 16px; }
        .info-card { background: #fafafa; border: 1px solid #f0f0f0; border-radius: 12px; padding: 20px; margin: 24px 0; }
        .info-row { display: flex; justify-content: space-between; align-items: center; padding: 8px 0; }
        .info-label { font-size: 13px; color: #999; }
        .info-value { font-size: 15px; font-weight: 600; color: #1a1a2e; }
        .cta-btn { display: inline-block; background: #1a1a2e; color: #ffffff; text-decoration: none; padding: 14px 36px; border-radius: 50px; font-size: 14px; font-weight: 600; letter-spacing: 0.5px; }
        .footer-text { text-align: center; padding: 24px 32px; font-size: 12px; color: #bbb; line-height: 1.5; }
    </style>
    """

def _extract_solid_color(gradient_str: str) -> str:
    """Extract the first hex color from a CSS gradient string."""
    if not gradient_str:
        return "#1a1a2e"
    import re
    match = re.search(r'#[0-9a-fA-F]{6}', gradient_str)
    return match.group(0) if match else "#1a1a2e"

def _logo_html():
    return f'<img src="{LOGO_URL}" alt="The Balance Nation" style="height:140px;width:auto;" />'

def _level_pill(level_name: str, bg_color: str = "#1a1a2e", text_color: str = "#ffffff"):
    return f'<span style="display:inline-block;background:{bg_color};color:{text_color};padding:8px 24px;border-radius:24px;font-size:14px;font-weight:600;letter-spacing:0.5px;">{level_name}</span>'

def build_welcome_email(nombre: str, level_name: str = "TBN Club", level_bg: str = "#1a1a2e", level_text: str = "#ffffff") -> tuple:
    subject = "Bienvenido/a a The Balance Nation"
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{_email_base_style()}</head><body>
    <div class="wrapper">
      <div class="card">
        <div class="logo-bar">
          {_logo_html()}
          <div class="divider"></div>
        </div>
        <div class="content">
          <h2>Bienvenido/a, {nombre}</h2>
          <p class="subtitle">Tu cuenta ha sido creada exitosamente</p>
          <p>A partir de ahora, cada vez que asistas a una clase el equipo validara tu visita. Acumula visitas para subir de nivel y desbloquear logros exclusivos.</p>
          <div class="info-card">
            <div class="info-row">
              <span class="info-label">Tu nivel inicial</span>
              {_level_pill(level_name, level_bg, level_text)}
            </div>
          </div>
          <p>Nos vemos en el estudio.</p>
          <p style="text-align:center;margin-top:28px;">
            <a href="https://badge-tracker-12.preview.emergentagent.com" class="cta-btn" style="color:#ffffff;">Ir a mi cuenta</a>
          </p>
        </div>
        <div class="footer-text">
          <p>The Balance Nation &middot; Pilates &amp; Fitness</p>
        </div>
      </div>
    </div>
    </body></html>"""
    return subject, html

def build_level_up_email(nombre: str, new_level_name: str, checkins_periodo: int, level_bg: str = "#1a1a2e", level_text: str = "#ffffff") -> tuple:
    subject = f"Subiste de nivel: {new_level_name}"
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{_email_base_style()}</head><body>
    <div class="wrapper">
      <div class="card">
        <div class="logo-bar">
          {_logo_html()}
          <div class="divider"></div>
        </div>
        <div class="content">
          <h2>Felicidades, {nombre}</h2>
          <p class="subtitle">Tu dedicacion tiene recompensa</p>
          <p>Has alcanzado un nuevo nivel en tu programa de fidelizacion.</p>
          <div style="text-align:center;margin:28px 0;">
            {_level_pill(new_level_name, level_bg, level_text)}
          </div>
          <div class="info-card">
            <div class="info-row">
              <span class="info-label">Visitas en este periodo</span>
              <span class="info-value">{checkins_periodo}</span>
            </div>
          </div>
          <p>Sigue asi y alcanza el siguiente nivel.</p>
          <p style="text-align:center;margin-top:28px;">
            <a href="https://badge-tracker-12.preview.emergentagent.com/dashboard" class="cta-btn" style="color:#ffffff;">Ver mi tarjeta</a>
          </p>
        </div>
        <div class="footer-text">
          <p>The Balance Nation &middot; Pilates &amp; Fitness</p>
        </div>
      </div>
    </div>
    </body></html>"""
    return subject, html

def build_level_down_email(nombre: str, new_level_name: str, checkins_periodo: int, checkins_required: int, level_bg: str = "#1a1a2e", level_text: str = "#ffffff") -> tuple:
    subject = f"Tu nivel ha cambiado a {new_level_name}"
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{_email_base_style()}</head><body>
    <div class="wrapper">
      <div class="card">
        <div class="logo-bar">
          {_logo_html()}
          <div class="divider"></div>
        </div>
        <div class="content">
          <h2>Hola, {nombre}</h2>
          <p class="subtitle">Tu periodo de evaluacion ha finalizado</p>
          <p>Tu nivel ha sido ajustado de acuerdo a tus visitas durante el ciclo anterior.</p>
          <div style="text-align:center;margin:28px 0;">
            {_level_pill(new_level_name, level_bg, level_text)}
          </div>
          <div class="info-card">
            <div class="info-row">
              <span class="info-label">Visitas registradas</span>
              <span class="info-value">{checkins_periodo}</span>
            </div>
            <div style="border-top:1px solid #f0f0f0;margin:8px 0;"></div>
            <div class="info-row">
              <span class="info-label">Visitas necesarias</span>
              <span class="info-value">{checkins_required}</span>
            </div>
          </div>
          <p>Un nuevo ciclo comienza hoy. Es un buen momento para retomar tu ritmo y recuperar tu nivel.</p>
          <p style="text-align:center;margin-top:28px;">
            <a href="https://badge-tracker-12.preview.emergentagent.com/dashboard" class="cta-btn" style="color:#ffffff;">Ver mi progreso</a>
          </p>
        </div>
        <div class="footer-text">
          <p>The Balance Nation &middot; Pilates &amp; Fitness</p>
        </div>
      </div>
    </div>
    </body></html>"""
    return subject, html

def build_weekly_summary_email(nombre: str, checkins_semana: int, checkins_periodo: int, nivel_nombre: str, dias_restantes: int, badges_recientes: list, level_bg: str = "#1a1a2e", level_text: str = "#ffffff") -> tuple:
    subject = "Tu resumen semanal - The Balance Nation"

    config_days = 30
    days_elapsed = max(0, config_days - dias_restantes)
    cycle_pct = min(100, round(days_elapsed / config_days * 100)) if config_days > 0 else 0

    badges_html = ""
    if badges_recientes:
        badge_items = ""
        for b in badges_recientes:
            badge_items += f'<div style="display:inline-block;background:#1a1a2e;color:#fff;padding:6px 16px;border-radius:20px;font-size:12px;font-weight:600;margin:4px 4px 4px 0;">{b}</div>'
        badges_html = f"""
        <div style="margin-top:24px;">
          <h3 style="font-size:13px;text-transform:uppercase;letter-spacing:2px;color:#999;margin:0 0 12px;font-weight:600;">Logros recientes</h3>
          {badge_items}
        </div>"""
    else:
        badges_html = """
        <div style="margin-top:24px;">
          <h3 style="font-size:13px;text-transform:uppercase;letter-spacing:2px;color:#999;margin:0 0 8px;font-weight:600;">Logros recientes</h3>
          <p style="font-size:14px;color:#bbb;margin:0;">Sin logros nuevos esta semana</p>
        </div>"""

    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <style>
        body {{ font-family: 'Helvetica Neue', Arial, sans-serif; margin: 0; padding: 0; background: #f2f2f2; color: #1a1a2e; -webkit-font-smoothing: antialiased; }}
        .wrapper {{ max-width: 600px; margin: 0 auto; padding: 40px 20px; }}
    </style>
    </head><body>
    <div class="wrapper">
      <!-- Header -->
      <div style="text-align:center;margin-bottom:32px;">
        <img src="{LOGO_URL}" alt="The Balance Nation" style="height:140px;width:auto;" />
        <p style="font-size:11px;color:#999;margin:10px 0 0;text-transform:uppercase;letter-spacing:2px;">Resumen Semanal</p>
      </div>

      <!-- Hero Card with level color -->
      <div style="background:{level_bg};border-radius:16px;padding:32px;margin-bottom:16px;text-align:center;">
        <p style="font-size:12px;text-transform:uppercase;letter-spacing:2px;color:{level_text};opacity:0.6;margin:0 0 8px;">Tu nivel actual</p>
        <h2 style="font-size:28px;color:{level_text};margin:0 0 4px;font-weight:700;">{nivel_nombre}</h2>
        <p style="font-size:13px;color:{level_text};opacity:0.5;margin:0;">Hola, {nombre}</p>
      </div>

      <!-- Stats Grid -->
      <div style="display:flex;gap:12px;margin-bottom:16px;">
        <div style="flex:1;background:#ffffff;border-radius:12px;padding:20px;text-align:center;">
          <p style="font-size:28px;font-weight:700;color:#1a1a2e;margin:0;">{checkins_semana}</p>
          <p style="font-size:12px;color:#999;margin:4px 0 0;text-transform:uppercase;letter-spacing:1px;">Esta semana</p>
        </div>
        <div style="flex:1;background:#ffffff;border-radius:12px;padding:20px;text-align:center;">
          <p style="font-size:28px;font-weight:700;color:#1a1a2e;margin:0;">{checkins_periodo}</p>
          <p style="font-size:12px;color:#999;margin:4px 0 0;text-transform:uppercase;letter-spacing:1px;">Del periodo</p>
        </div>
        <div style="flex:1;background:#ffffff;border-radius:12px;padding:20px;text-align:center;">
          <p style="font-size:28px;font-weight:700;color:#1a1a2e;margin:0;">{dias_restantes}</p>
          <p style="font-size:12px;color:#999;margin:4px 0 0;text-transform:uppercase;letter-spacing:1px;">Dias restantes</p>
        </div>
      </div>

      <!-- Cycle Progress -->
      <div style="background:#ffffff;border-radius:12px;padding:20px;margin-bottom:16px;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
          <span style="font-size:13px;font-weight:600;color:#1a1a2e;">Progreso del ciclo</span>
          <span style="font-size:13px;color:#999;">{cycle_pct}%</span>
        </div>
        <div style="background:#f0f0f0;border-radius:6px;height:8px;overflow:hidden;">
          <div style="background:{level_bg};height:100%;border-radius:6px;width:{cycle_pct}%;"></div>
        </div>
        <p style="font-size:12px;color:#bbb;margin:8px 0 0;">Dia {days_elapsed} de {config_days}</p>
      </div>

      <!-- Badges Section -->
      <div style="background:#ffffff;border-radius:12px;padding:20px;margin-bottom:16px;">
        {badges_html}
      </div>

      <!-- CTA -->
      <div style="text-align:center;margin:28px 0;">
        <a href="https://badge-tracker-12.preview.emergentagent.com/dashboard" style="display:inline-block;background:#1a1a2e;color:#ffffff;text-decoration:none;padding:14px 36px;border-radius:50px;font-size:14px;font-weight:600;letter-spacing:0.5px;">Ver mi dashboard</a>
      </div>

      <!-- Footer -->
      <div style="text-align:center;padding:16px 0;">
        <p style="font-size:11px;color:#ccc;margin:0;">The Balance Nation &middot; Pilates &amp; Fitness</p>
      </div>
    </div>
    </body></html>"""
    return subject, html

def send_brevo_email(to_email: str, to_name: str, subject: str, html_content: str):
    """Send a transactional email via Brevo. Fire-and-forget, logs errors."""
    if not BREVO_API_KEY:
        logger.warning("BREVO_API_KEY not set, skipping email send")
        return None
    try:
        email = sib_api_v3_sdk.SendSmtpEmail(
            sender={"email": BREVO_SENDER_EMAIL, "name": BREVO_SENDER_NAME},
            to=[{"email": to_email, "name": to_name}],
            subject=subject,
            html_content=html_content
        )
        response = brevo_email_api.send_transac_email(email)
        logger.info(f"Brevo email sent to {to_email}: {subject} (id={response.message_id})")
        return response
    except BrevoApiException as e:
        logger.error(f"Brevo API error sending to {to_email}: {e.status} {e.body}")
        return None
    except Exception as e:
        logger.error(f"Error sending Brevo email to {to_email}: {e}")
        return None
