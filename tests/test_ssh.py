from sysguard.checks import check_ssh_config


def test_check_ssh_config_flags_insecure_values_case_insensitively():
    findings = check_ssh_config("# PermitRootLogin yes\nPermitRootLogin yes\nPasswordAuthentication YES\n")
    assert [f.check for f in findings] == ["ssh.root_login", "ssh.password_auth"]
    assert all(f.severity == "warning" for f in findings)


def test_check_ssh_config_accepts_hardened_values_and_comments():
    assert check_ssh_config("# PermitRootLogin yes\nPermitRootLogin prohibit-password\n") == []
