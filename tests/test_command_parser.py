from clawgraph.sidecar.command_parser import parse_command


def test_parse_command_variants():
    samples = [
        "/clawgraph incident room=301 severity=high",
        "Bot: /clawgraph incident room=301 severity=high",
        "/clawgraph: incident room=301 severity=high",
        "/clawgraph@openclaw incident room=301 severity=high",
        "/clawgraph@openclaw: incident room=301 severity=high",
    ]
    for sample in samples:
        cmd = parse_command(sample, prefix="/clawgraph")
        assert cmd is not None
        assert cmd.name == "incident"
        assert cmd.args["room"] == "301"
        assert cmd.args["severity"] == "high"


def test_parse_command_requires_action():
    assert parse_command("/clawgraph", prefix="/clawgraph") is None
