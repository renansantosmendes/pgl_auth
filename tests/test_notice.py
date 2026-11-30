"""Testes da mensagem exibida após o cadastro."""

from __future__ import annotations

from datetime import datetime

from pgl_auth.notice import (
    CONFIRMATION_MINUTES,
    CONFIRMATION_SUBJECT,
    build_registration_notice,
)

SENT_AT = datetime(2026, 11, 30, 19, 5, 12)
EMAIL = "2021012345@pucminas.edu.br"


def make_notice(**kwargs):
    arguments = {
        "registration_number": "2021012345",
        "email": EMAIL,
        "sent_at": SENT_AT,
    }
    arguments.update(kwargs)
    return build_registration_notice(**arguments)


def test_notice_names_the_address_that_receives_the_link():
    notice = make_notice()

    assert f"E-mail de confirmação enviado para: {EMAIL}" in notice
    assert f"link de validação em {EMAIL}" in notice


def test_notice_states_that_the_account_is_not_active_yet():
    assert "Sua conta ainda NÃO está ativa" in make_notice()


def test_notice_gives_the_deadline_in_minutes():
    notice = make_notice()

    assert CONFIRMATION_MINUTES == 10
    assert "Você tem 10 minutos" in notice


def test_notice_uses_a_custom_validity_when_given():
    assert "Você tem 30 minutos" in make_notice(validity_minutes=30)


def test_notice_tells_the_student_the_subject_and_the_spam_folder():
    notice = make_notice()

    assert f'Assunto: "{CONFIRMATION_SUBJECT}"' in notice
    assert "spam" in notice


def test_notice_log_lines_carry_the_timestamp_and_level():
    first_line, second_line, third_line = make_notice().splitlines()[:3]

    assert first_line == (
        "[pgl_auth] 2026-11-30 19:05:12 | INFO  | "
        "Cadastro recebido para a matrícula 2021012345"
    )
    assert second_line.startswith("[pgl_auth] 2026-11-30 19:05:12 | INFO  | ")
    assert third_line.startswith("[pgl_auth] 2026-11-30 19:05:12 | AVISO | ")


def test_notice_tells_the_student_the_login_command():
    assert "pgl-auth 2021012345" in make_notice()


def test_notice_never_contains_a_password_argument():
    notice = build_registration_notice(
        "2021012345",
        EMAIL,
        SENT_AT,
    )

    assert "senha:" not in notice.lower()
