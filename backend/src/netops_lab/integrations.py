"""Informational catalog for optional external network lab platforms."""

INTEGRATIONS = [
    {
        "id": "containerlab",
        "name": "Containerlab",
        "summary": "Build container-based network topologies and manage lab lifecycle on a Linux host.",
        "mode": "optional_external_lab",
        "status": "not_connected",
        "docs_url": "https://containerlab.dev/",
        "capabilities": ["Topology as code", "Container-based nodes", "Lab lifecycle"],
    },
    {
        "id": "gns3",
        "name": "GNS3",
        "summary": "Design and emulate multi-vendor network topologies with a graphical lab workspace.",
        "mode": "optional_external_lab",
        "status": "not_connected",
        "docs_url": "https://docs.gns3.com/",
        "capabilities": ["Visual topology", "Network emulation", "Packet-level labs"],
    },
    {
        "id": "eve-ng",
        "name": "EVE-NG",
        "summary": "Run advanced multi-vendor network emulation scenarios in a dedicated lab environment.",
        "mode": "optional_external_lab",
        "status": "not_connected",
        "docs_url": "https://www.eve-ng.net/",
        "capabilities": ["Multi-vendor labs", "Virtual appliances", "Advanced scenarios"],
    },
]
