from sysguard.checks import check_ssh_config
from sysguard.host import HostReader


def test_include_dropins_are_read_in_glob_order_and_first_value_wins(tmp_path):
    dropins = tmp_path / "sshd_config.d"
    dropins.mkdir()
    (dropins / "10-first.conf").write_text("PermitRootLogin yes\n")
    (dropins / "20-second.conf").write_text("PasswordAuthentication yes\n")
    main = tmp_path / "sshd_config"
    main.write_text(
        f"Include {dropins}/*.conf\nPermitRootLogin prohibit-password\n", encoding="utf-8"
    )
    text = HostReader(ssh_path=main).ssh_config()
    assert text.index("PermitRootLogin yes") < text.index("PasswordAuthentication yes")
    assert text.index("PasswordAuthentication yes") < text.index("PermitRootLogin prohibit-password")
    findings = check_ssh_config(text)
    assert [f.check for f in findings] == ["ssh.root_login", "ssh.password_auth"]


def test_relative_include_resolves_next_to_main_config(tmp_path):
    dropins = tmp_path / "sshd_config.d"
    dropins.mkdir()
    (dropins / "a.conf").write_text("X11Forwarding yes\n")
    main = tmp_path / "sshd_config"
    main.write_text("Include sshd_config.d/*.conf\n", encoding="utf-8")
    assert [f.check for f in check_ssh_config(HostReader(ssh_path=main).ssh_config())] == [
        "ssh.x11_forwarding"
    ]


def test_symlinked_dropin_is_ignored(tmp_path):
    dropins = tmp_path / "sshd_config.d"
    dropins.mkdir()
    target = tmp_path / "outside.conf"
    target.write_text("PermitRootLogin yes\n")
    (dropins / "a.conf").symlink_to(target)
    main = tmp_path / "sshd_config"
    main.write_text(f"Include {dropins}/*.conf\n", encoding="utf-8")
    assert check_ssh_config(HostReader(ssh_path=main).ssh_config()) == []


def test_missing_include_glob_is_not_fatal(tmp_path):
    main = tmp_path / "sshd_config"
    main.write_text(f"Include {tmp_path}/absent/*.conf\nPermitRootLogin no\n", encoding="utf-8")
    assert check_ssh_config(HostReader(ssh_path=main).ssh_config()) == []
