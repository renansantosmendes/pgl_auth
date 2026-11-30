"""Message shown to the student after a registration is accepted."""

from datetime import datetime

CONFIRMATION_MINUTES = 10
CONFIRMATION_SUBJECT = "Confirm your sign-up - pgl_auth"
LOG_PREFIX = "[pgl_auth]"
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


def build_registration_notice(
    registration_number: str,
    email: str,
    sent_at: datetime,
    validity_minutes: int = CONFIRMATION_MINUTES,
) -> str:
    """Build the log-style notice that explains the confirmation e-mail.

    The notice names the address that receives the confirmation link, says
    that the account is not active yet and states how long the link is valid.
    It never contains the password.

    Parameters
    ----------
    registration_number : str
        Registration number that was accepted by the server.
    email : str
        Institutional e-mail address that receives the confirmation link.
    sent_at : datetime
        Moment of the request, shown in the log lines.
    validity_minutes : int
        Minutes the student has to open the link. Defaults to 10.

    Returns
    -------
    str
        Multi-line text ready to be printed.

    Example
    -------
    >>> from datetime import datetime
    >>> notice = build_registration_notice(
    ...     "2021012345",
    ...     "2021012345@pucminas.edu.br",
    ...     datetime(2026, 11, 30, 19, 5, 12),
    ... )
    >>> print(notice.splitlines()[0])  # doctest: +ELLIPSIS
    [pgl_auth] 2026-11-30 19:05:12 | INFO  | Cadastro recebido ...
    """
    timestamp = sent_at.strftime(TIMESTAMP_FORMAT)
    log_lines = [
        _log_line(timestamp, "INFO ", f"Cadastro recebido para a matrícula {registration_number}"),
        _log_line(timestamp, "INFO ", f"E-mail de confirmação enviado para: {email}"),
        _log_line(timestamp, "AVISO", "Sua conta ainda NÃO está ativa. Falta confirmar o e-mail."),
    ]
    steps = [
        "O que acontece agora:",
        f"  1. Você vai receber um e-mail com um link de validação em {email}.",
        f"     Assunto: \"{CONFIRMATION_SUBJECT}\"",
        "     Se não aparecer na caixa de entrada, verifique o spam ou o lixo eletrônico.",
        "  2. Abra o link desse e-mail para confirmar o seu cadastro.",
        f"  3. Você tem {validity_minutes} minutos, a partir do envio, para abrir o link.",
        "     Depois desse prazo, o link expira e você precisa refazer o cadastro.",
        "  4. Após confirmar, entre com a sua matrícula e a senha que você escolheu:",
        f"     pgl-auth {registration_number}",
    ]
    footer = [
        "Enquanto o link não for aberto, o login retorna erro.",
        "Não compartilhe o link: ele dá acesso à sua conta.",
    ]
    return "\n".join(log_lines + [""] + steps + [""] + footer)


def _log_line(
    timestamp: str,
    level: str,
    text: str,
) -> str:
    """Format one line of the notice like a library log entry.

    Parameters
    ----------
    timestamp : str
        Time already formatted with ``TIMESTAMP_FORMAT``.
    level : str
        Log level padded to five characters, such as ``INFO `` or ``AVISO``.
    text : str
        Message of the log entry.

    Returns
    -------
    str
        Line in the form ``[pgl_auth] <timestamp> | <level> | <text>``.
    """
    return f"{LOG_PREFIX} {timestamp} | {level} | {text}"
