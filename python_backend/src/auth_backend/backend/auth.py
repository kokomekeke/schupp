import flask
from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from flask_mail import Message
from werkzeug.security import generate_password_hash, check_password_hash

from .models.User import User
from . import db, mail

auth = Blueprint('auth', __name__)


def send_welcome_email(user):
    """Üdvözlő email küldése regisztráció után."""
    try:
        msg = Message(
            subject='Sikeres regisztráció – Üdvözlünk!',
            recipients=[user.email],
        )
        msg.html = f"""
        <!DOCTYPE html>
        <html lang="hu">
        <head>
          <meta charset="UTF-8"/>
          <style>
            body {{ font-family: 'Segoe UI', Arial, sans-serif; background:#f4f4f7; margin:0; padding:0; }}
            .wrapper {{ max-width:560px; margin:40px auto; background:#ffffff;
                        border-radius:12px; overflow:hidden;
                        box-shadow:0 4px 24px rgba(0,0,0,0.08); }}
            .header {{ background:linear-gradient(135deg,#7c6baf,#c8a96e);
                       padding:40px 32px; text-align:center; }}
            .header h1 {{ color:#fff; font-size:26px; margin:0; font-weight:600; }}
            .header p  {{ color:rgba(255,255,255,0.85); margin:8px 0 0; font-size:14px; }}
            .body {{ padding:36px 32px; color:#333; }}
            .body h2 {{ font-size:20px; color:#1a1a2e; margin:0 0 12px; }}
            .body p  {{ font-size:15px; line-height:1.7; color:#555; margin:0 0 16px; }}
            .info-box {{ background:#f8f7ff; border:1px solid #e0dcf5;
                         border-radius:8px; padding:16px 20px; margin:20px 0; }}
            .info-box span {{ font-size:13px; color:#888; display:block; }}
            .info-box strong {{ font-size:15px; color:#3a3a5c; }}
            .footer {{ background:#f8f8fb; padding:20px 32px;
                       text-align:center; font-size:12px; color:#aaa; }}
          </style>
        </head>
        <body>
          <div class="wrapper">
            <div class="header">
              <h1>✦ Üdvözlünk!</h1>
              <p>Sikeresen létrehoztad fiókodat</p>
            </div>
            <div class="body">
              <h2>Szia, {user.name}! 👋</h2>
              <p>Örömmel értesítünk, hogy regisztrációd sikeresen megtörtént.
                 Mostantól be tudsz jelentkezni a rendszerbe.</p>
              <div class="info-box">
                <span>Regisztrált email cím</span>
                <strong>{user.email}</strong>
              </div>
              <p>Ha nem te hoztad létre ezt a fiókot, kérjük azonnal jelezd nekünk.</p>
            </div>
            <div class="footer">
              Ez egy automatikus üzenet, kérjük ne válaszolj rá.
            </div>
          </div>
        </body>
        </html>
        """
    except Exception as e:
        # Email küldési hiba nem blokkolja a regisztrációt
        print(f"[MAIL ERROR] Nem sikerült emailt küldeni: {e}")


# ── Bejelentkezés ─────────────────────────────────────────────────────────────
@auth.route('/api/login', methods=['POST'])
def login():
    data     = request.get_json(silent=True) or {}
    email    = data.get('email', '').strip().lower()
    password = data.get('password', '')
    remember = bool(data.get('remember', False))

    if not email or not password:
        return jsonify({'error': 'Email és jelszó megadása kötelező'}), 400

    user = User.query.filter_by(email=email).first()

    if not user or not check_password_hash(user.password, password):
        return jsonify({'error': 'Hibás email cím vagy jelszó'}), 401

    login_user(user, remember=remember)

    flask.flash("Logged in successfully.")

    next = flask.request.args.get('next')



    return jsonify({'message': 'Sikeres bejelentkezés', 'user': user.to_dict()}), 200


# ── Regisztráció ──────────────────────────────────────────────────────────────
@auth.route('/api/signup', methods=['POST'])
def signup():
    data     = request.get_json(silent=True) or {}
    email    = data.get('email', '').strip().lower()
    name     = data.get('name', '').strip()
    password = data.get('password', '')

    if not email or not name or not password:
        return jsonify({'error': 'Minden mező kitöltése kötelező'}), 400

    if len(password) < 6:
        return jsonify({'error': 'A jelszónak legalább 6 karakter hosszúnak kell lennie'}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Ez az email cím már foglalt'}), 409

    new_user = User(
        email    = email,
        name     = name,
        password = generate_password_hash(password),
    )
    db.session.add(new_user)
    db.session.commit()

    # ── Üdvözlő email küldése ─────────────────────────────────────────────────
    send_welcome_email(new_user)

    return jsonify({'message': 'Sikeres regisztráció'}), 201


# ── Kijelentkezés ─────────────────────────────────────────────────────────────
@auth.route('/api/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return jsonify({'message': 'Sikeres kijelentkezés'}), 200


# ── Aktuális felhasználó lekérdezése ──────────────────────────────────────────
@auth.route('/api/me', methods=['GET'])
@login_required
def me():
    return jsonify({'user': current_user.to_dict()}), 200