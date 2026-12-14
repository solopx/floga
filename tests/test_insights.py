from datetime import datetime, timedelta

import insights
from insights import HIGH, INFO, MEDIUM, analyze, report_text

T0 = datetime(2025, 3, 10, 8, 0)


def _log(minutes, **kv):
    dt = T0 + timedelta(minutes=minutes)
    kv.setdefault("date", f"{dt:%Y-%m-%d}")
    kv.setdefault("time", f"{dt:%H:%M:%S}")
    return {**{k: str(v) for k, v in kv.items()}, "_dt": dt}


def _titles(report, severity=None):
    return [f.title for f in report.findings if severity is None or f.severity == severity]


def _vpn_ok(minutes, user, ip, tid, hours=4, nbytes=100_000_000):
    up = _log(minutes, subtype="vpn", action="tunnel-up", user=user, remip=ip, tunnelid=tid, tunneltype="ssl-tunnel")
    down = _log(minutes + hours * 60, subtype="vpn", action="tunnel-down", user=user, remip=ip, tunnelid=tid,
                duration=hours * 3600, sentbyte=nbytes, rcvdbyte=0)
    return [up, down]


def _vpn_fail(minutes, user, ip, reason="sslvpn_login_permission_denied"):
    return _log(minutes, subtype="vpn", action="ssl-login-fail", user=user, remip=ip, reason=reason,
                logdesc="SSL VPN login fail")


def test_empty_report():
    report = analyze([], [])
    assert report.total == 0 and report.findings == [] and report.sections == []


def test_findings_sorted_by_severity():
    logs = [_log(i * 0.1, srcip="45.1.1.1", dstip="10.0.0.1", dstport=p, action="deny") for i, p in enumerate(range(1, 60))]
    logs += [_log(100 + i, srcip=f"8.8.{i}.1", dstip="10.0.0.5", dstport="3389", action="close") for i in range(3)]
    ranks = [insights.SEVERITY_RANK[f.severity] for f in analyze(logs).findings]
    assert ranks == sorted(ranks)


def test_password_spray_detected_and_spray_failures_not_blamed_on_users():
    logs = [_vpn_fail(i * 0.2, f"user{i % 8}", "91.240.118.172",
                      "sslvpn_login_unknown_user" if i % 2 else "sslvpn_login_permission_denied") for i in range(40)]
    logs += _vpn_ok(60, "user1", "177.10.10.10", "1")
    report = analyze(logs)
    spray = [f for f in report.findings if f.title.startswith("Ataque de senhas")]
    assert len(spray) == 1 and spray[0].severity == MEDIUM
    assert "40 falhas contra 8 usuários" in spray[0].detail
    assert spray[0].link.filters == (("remip", "==", "91.240.118.172"),)
    assert spray[0].link.period is not None
    assert not any(t.startswith("Login bem-sucedido") for t in _titles(report))
    assert not any(t.startswith("Força bruta") for t in _titles(report))


def test_brute_force_then_success_is_high():
    logs = [_vpn_fail(i, "mcosta", "5.188.86.37") for i in range(12)]
    logs += _vpn_ok(30, "mcosta", "5.188.86.37", "9")
    report = analyze(logs)
    assert "Força bruta contra o usuário mcosta" in _titles(report, MEDIUM)
    assert "Login bem-sucedido após falhas: mcosta" in _titles(report, HIGH)


def test_few_failures_before_success_is_not_flagged():
    logs = [_vpn_fail(i, "ana", "177.1.1.1") for i in range(2)]
    logs += _vpn_ok(5, "ana", "177.1.1.1", "1")
    assert not any(t.startswith("Login bem-sucedido") for t in _titles(analyze(logs)))


def test_vpn_off_hours_concurrent_and_big_session():
    logs = []
    for day in range(5):
        logs += _vpn_ok(day * 1440, "rsouza", "200.1.1.1", f"a{day}", hours=6)
    logs += _vpn_ok(60, "rsouza", "102.89.45.12", "b1", hours=1)
    logs += _vpn_ok(5 * 1440 + 19 * 60, "admin.ti", "200.9.9.9", "c1", hours=1, nbytes=5 * 1024 ** 3)
    report = analyze(logs)
    titles = _titles(report)
    assert "Sessões VPN simultâneas de IPs diferentes: rsouza" in titles
    assert "Acesso VPN de madrugada: admin.ti" in titles
    assert "Volume alto em sessão VPN: admin.ti" in titles
    vpn = next(s for s in report.sections if s.title == "Acessos VPN")
    assert vpn.items[0].label == "Logins com sucesso" and vpn.items[0].value == "7"


def test_ipsec_flapping():
    logs = []
    for i in range(5):
        logs.append(_log(i * 10, vpntunnel="TO-RJ", action="tunnel-down", subtype="vpn"))
        logs.append(_log(i * 10 + 1, vpntunnel="TO-RJ", action="negotiate", status="negotiate_error", level="error"))
        logs.append(_log(i * 10 + 2, vpntunnel="TO-RJ", action="tunnel-up", subtype="vpn"))
    report = analyze(logs)
    flap = next(f for f in report.findings if f.title == "Túnel IPsec instável: TO-RJ")
    assert flap.severity == MEDIUM and flap.detail.startswith("5 quedas e 5 erros")
    assert "Acessos VPN" in report.not_applicable


def _scan_titles(logs):
    return {f.title: f.severity for f in analyze(logs).findings}


def test_outbound_browsing_to_many_hosts_is_not_a_scan():
    logs = [_log(i * 0.1, srcip="192.168.99.5", dstip=f"142.250.{i}.10", dstport="443", action="close") for i in range(72)]
    assert _scan_titles(logs) == {}


def test_inbound_scan_severity_depends_on_what_passed():
    blocked = [_log(p * 0.1, srcip="45.95.147.236", dstip="200.1.1.1", dstport=p, action="deny") for p in range(1, 61)]
    assert _scan_titles(blocked) == {"Varredura de portas vinda da internet: 45.95.147.236": MEDIUM}
    passed = [_log(p * 0.1, srcip="45.95.147.236", dstip="200.1.1.1", dstport=p,
                   action="close" if p % 5 == 0 else "deny") for p in range(1, 61)]
    assert _scan_titles(passed) == {"Varredura de portas vinda da internet: 45.95.147.236": HIGH}


def test_internal_sweep_is_high():
    logs = [_log(i * 0.1, srcip="10.10.5.50", dstip=f"10.10.1.{i}", dstport="445", action="close") for i in range(25)]
    assert _scan_titles(logs) == {"Varredura de hosts na rede interna: 10.10.5.50": HIGH}


def test_internal_host_using_many_ports_on_external_destination_is_medium():
    logs = [_log(p * 0.1, srcip="192.168.99.3", dstip="147.52.159.50", dstport=10000 + p, action="close") for p in range(63)]
    assert _scan_titles(logs) == {"Muitas portas para um destino externo: 192.168.99.3": MEDIUM}


def test_outbound_sweep_on_uncommon_port_is_medium():
    logs = [_log(i * 0.1, srcip="10.0.0.9", dstip=f"52.1.{i}.1", dstport="25", action="close") for i in range(30)]
    assert _scan_titles(logs) == {"Muitos destinos externos na porta 25: 10.0.0.9": MEDIUM}


def test_exposed_service_counts_fortigate_session_actions_as_allowed():
    logs = [_log(i, srcip=f"177.{i}.1.1", dstip="10.0.0.20", dstport="3389", action=a)
            for i, a in enumerate(["close", "timeout", "server-rst", "deny"])]
    logs.append(_log(10, srcip="10.1.1.1", dstip="10.0.0.20", dstport="3389", action="close"))
    finding = next(f for f in analyze(logs).findings if f.title.startswith("RDP"))
    assert finding.severity == HIGH and finding.detail.startswith("3 conexões permitidas de 3 IPs públicos")


def test_utm_ips_virus_admin():
    logs = [_log(i, attack="Log4j.RCE", action="dropped", srcip="1.2.3.4", severity="critical") for i in range(3)]
    logs.append(_log(5, attack="FortiOS.Heap.Overflow", action="detected", srcip="5.6.7.8"))
    logs.append(_log(6, virus="EICAR_TEST_FILE", action="blocked", dstip="10.0.0.9"))
    logs.append(_log(7, virus="W32/Agent!tr", action="monitored", dstip="10.0.0.8"))
    logs += [_log(10 + i, logdesc="Admin login failed", action="login", status="failed", user="admin",
                  srcip="185.224.128.84") for i in range(6)]
    report = analyze(logs)
    high = _titles(report, HIGH)
    assert "Ataque IPS não bloqueado: FortiOS.Heap.Overflow" in high
    assert "Malware não bloqueado: W32/Agent!tr" in high
    assert "Tentativas de login administrativo de 185.224.128.84" in high
    assert "Malware detectado e bloqueado: EICAR_TEST_FILE" in _titles(report, MEDIUM)


def test_spike_not_duplicated_when_explained_by_other_finding():
    logs = [_log(h * 60 + m, srcip="10.0.0.1", action="accept") for h in range(24) for m in (0, 30)]
    logs += [_vpn_fail(600 + i * 0.05, f"u{i % 6}", "91.1.1.1") for i in range(300)]
    report = analyze(logs)
    assert any(t.startswith("Ataque de senhas") for t in _titles(report))
    assert not any(t.startswith("Pico anômalo") for t in _titles(report))
    volume = next(s for s in report.sections if s.title == "Volume ao longo do tempo")
    assert volume.items[0].value == "302 registros"


def test_spike_reported_when_unexplained():
    logs = [_log(h * 60 + m, srcip="10.0.0.1", action="accept") for h in range(24) for m in (0, 30)]
    logs += [_log(600 + i * 0.1, srcip="10.0.0.2", action="accept", logdesc="burst") for i in range(200)]
    spike = next(f for f in analyze(logs).findings if f.title.startswith("Pico anômalo"))
    assert spike.severity == MEDIUM and "predomina: burst" in spike.detail


def test_not_applicable_lists_missing_analyses():
    report = analyze([_log(0, level="information", msg="x")])
    assert {"Acessos VPN", "Ataques IPS", "Varredura de portas / hosts"} <= set(report.not_applicable)


def test_report_text_contains_findings_and_sections():
    logs = [_vpn_fail(i, "mcosta", "5.188.86.37") for i in range(12)]
    text = report_text(analyze(logs), "Insights — vpn.log")
    assert text.startswith("Insights — vpn.log\n")
    assert "[MÉDIA] Força bruta contra o usuário mcosta" in text
    assert "ACESSOS VPN" in text


def test_info_severity_used_for_long_session():
    logs = _vpn_ok(0, "jp", "200.1.1.1", "1", hours=16)
    finding = next(f for f in analyze(logs).findings if f.title == "Sessão VPN longa: jp")
    assert finding.severity == INFO


def _inbound(minutes, src, port="443", action="close", **kv):
    return _log(minutes, srcip=src, dstip="200.150.10.5", dstport=port, action=action,
                **({"tranip": "10.10.0.30", "tranport": port} if action != "deny" else {}), **kv)


def test_published_service_inventory_uses_vip_translation_and_blocked_share():
    logs = [_inbound(i, f"177.1.{i}.1") for i in range(9)] + [_inbound(20, "45.1.1.1", action="deny")]
    report = analyze(logs)
    section = next(s for s in report.sections if s.title == "Serviços publicados na internet")
    item = section.items[0]
    assert (item.label, item.value, item.note) == ("10.10.0.30:443", "9 conexões", "9 origens · 10% bloqueado")
    assert item.link.filters == (("tranip", "==", "10.10.0.30"), ("tranport", "==", "443"))
    assert report.findings == []


def test_bruteforce_on_published_sensitive_service_is_merged_into_high_finding():
    logs = [_inbound(i * 0.1, "116.98.1.77", port="22") for i in range(40)]
    findings = analyze(logs).findings
    assert [(f.severity, f.title) for f in findings] == [(HIGH, "SSH (10.10.0.30:22) acessível a partir da internet")]
    assert "116.98.1.77 abriu 40 conexões" in findings[0].detail and "força bruta" in findings[0].detail


def test_web_burst_needs_higher_threshold_and_is_medium():
    few = [_inbound(i * 0.01, "81.19.140.7") for i in range(100)]
    assert analyze(few).findings == []
    many = [_inbound(i * 0.01, "81.19.140.7") for i in range(400)]
    assert [(f.severity, f.title) for f in analyze(many).findings] == [(MEDIUM, "Possível força bruta contra 10.10.0.30:443")]


def test_inbound_spike_on_published_service():
    logs = [_inbound(h * 60, f"177.2.{h}.1") for h in range(24)]
    logs += [_inbound(600 + i * 0.02, f"189.{i % 200}.1.1") for i in range(1000)]
    titles = [(f.severity, f.title) for f in analyze(logs).findings]
    assert (MEDIUM, "Pico de acessos a 10.10.0.30:443") in titles
    assert not any(t.startswith("Pico anômalo") for _, t in titles)
