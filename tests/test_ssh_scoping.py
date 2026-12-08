from sysguard.checks import check_ssh_config


def test_tab_separated_directive_is_detected():
    findings = check_ssh_config("PermitRootLogin\tyes\n")
    assert [f.check for f in findings] == ["ssh.root_login"]


def test_first_assignment_within_a_scope_wins():
    assert [f.check for f in check_ssh_config("PermitRootLogin yes\nPermitRootLogin no\n")] == ["ssh.root_login"]
    assert check_ssh_config("PermitRootLogin no\nPermitRootLogin yes\n") == []


def test_inline_comment_does_not_hide_an_insecure_value():
    findings = check_ssh_config("PasswordAuthentication yes # needed for legacy client\n")
    assert [f.check for f in findings] == ["ssh.password_auth"]


def test_match_scoped_directive_reports_its_scope():
    findings = check_ssh_config("Match User alice\nPermitRootLogin yes\n")
    assert len(findings) == 1
    assert findings[0].detail == {"scope": "Match User alice"}


def test_global_value_survives_a_safe_match_override():
    findings = check_ssh_config("PermitRootLogin yes\nMatch User alice\nPermitRootLogin no\n")
    assert len(findings) == 1
    assert findings[0].detail == {"scope": "global"}
