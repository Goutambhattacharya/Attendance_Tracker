from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, Response
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from datetime import datetime
from app.models import User, Attendance
from app import db, mail
from flask_mail import Message
import csv

routes_bp = Blueprint("routes", __name__)

# Serializer for password reset tokens
def get_serializer():
    return URLSafeTimedSerializer(current_app.config['SECRET_KEY'])

# ------------------ Home Redirect ------------------
@routes_bp.route("/")
@login_required
def home():
    return redirect(url_for("routes.attendance_form"))

# ------------------ Registration ------------------
@routes_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        role = request.form.get("role", "employee")  # default to employee

        if password != confirm_password:
            flash("Passwords do not match", "danger")
            return redirect(url_for("routes.register"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered", "danger")
            return redirect(url_for("routes.register"))

        new_user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            role=role
        )
        db.session.add(new_user)
        db.session.commit()
        flash("Registration successful! You can now login.", "success")
        return redirect(url_for("routes.login"))

    return render_template("register.html")

# ------------------ Login ------------------
@routes_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("routes.attendance_form"))

    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash("Logged in successfully!", "success")
            return redirect(url_for("routes.attendance_form"))
        else:
            flash("Invalid email or password", "danger")
    return render_template("login.html")

# ------------------ Logout ------------------
@routes_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("routes.login"))

# ------------------ Attendance ------------------
@routes_bp.route("/attendance", methods=["GET", "POST"])
@login_required
def attendance_form():
    today = datetime.now().date()
    existing_attendance = Attendance.query.filter_by(user_id=current_user.id, date=today).first()

    if request.method == "POST":
        if existing_attendance:
            flash("You have already submitted your attendance for today!", "warning")
        else:
            new_attendance = Attendance(
                user_id=current_user.id,
                timestamp=datetime.now(),
                date=today,
                status=request.form.get("status")
            )
            db.session.add(new_attendance)
            db.session.commit()
            flash("Attendance submitted!", "success")
            return redirect(url_for("routes.attendance_form"))

    history = Attendance.query.filter_by(user_id=current_user.id).order_by(Attendance.timestamp.desc()).all()
    return render_template(
        "attendance_form.html",
        now=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        history=history,
        existing_attendance=existing_attendance
    )

# ------------------ Forgot Password ------------------
@routes_bp.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    s = get_serializer()
    if request.method == "POST":
        email = request.form.get("email")
        user = User.query.filter_by(email=email).first()
        if user:
            token = s.dumps(user.email, salt="password-reset-salt")
            reset_link = url_for("routes.reset_password", token=token, _external=True)

            msg = Message(
                subject="Attendance Tracker Password Reset",
                sender=current_app.config['MAIL_USERNAME'],
                recipients=[user.email],
                body=f"Hi {user.username},\n\nClick the link below to reset your password:\n{reset_link}\n\nIf you did not request this, please ignore this email."
            )
            mail.send(msg)
            flash("Password reset link sent to your email!", "info")
        else:
            flash("Email not found!", "danger")
        return redirect(url_for("routes.forgot_password"))
    return render_template("forgot_password.html")

# ------------------ Reset Password ------------------
@routes_bp.route("/reset_password/<token>", methods=["GET", "POST"])
def reset_password(token):
    s = get_serializer()
    try:
        email = s.loads(token, salt="password-reset-salt", max_age=3600)  # 1 hour expiry
    except SignatureExpired:
        flash("The reset link has expired.", "danger")
        return redirect(url_for("routes.forgot_password"))
    except BadSignature:
        flash("Invalid reset token.", "danger")
        return redirect(url_for("routes.forgot_password"))

    user = User.query.filter_by(email=email).first()
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("routes.forgot_password"))

    if request.method == "POST":
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        if password != confirm_password:
            flash("Passwords do not match!", "danger")
            return redirect(url_for("routes.reset_password", token=token))

        user.password_hash = generate_password_hash(password)
        db.session.commit()
        flash("Password reset successful! You can now login.", "success")
        return redirect(url_for("routes.login"))

    return render_template("reset_password.html")

# ------------------ Download Attendance CSV (Manager only) ------------------
@routes_bp.route("/download_attendance")
@login_required
def download_attendance():
    if current_user.role != 'manager':
        flash("You are not authorized to access this page.", "danger")
        return redirect(url_for("routes.attendance_form"))

    all_attendance = Attendance.query.join(User).add_columns(
        User.username, User.email, Attendance.date, Attendance.timestamp, Attendance.status
    ).order_by(Attendance.date.desc()).all()

    def generate():
        yield ','.join(["Username", "Email", "Date", "Timestamp", "Status"]) + '\n'
        for record in all_attendance:
            rec = record
            yield f"{rec.username},{rec.email},{rec.date},{rec.timestamp},{rec.status}\n"

    return Response(generate(), mimetype='text/csv',
                    headers={"Content-Disposition": "attachment;filename=attendance.csv"})
