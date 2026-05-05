#!/usr/bin/env python3

import subprocess
import sys

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich import box
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "rich", "--quiet"])
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    from rich import box

console = Console()

# ── Diagramme architecture ──

DIAGRAM = """
        [bold cyan]┌─────────────────────┐[/bold cyan]
        [bold cyan]│      router1        │[/bold cyan]
        [bold cyan]│   10.0.12.10        │[/bold cyan]
        [bold cyan]│   OSPF Area 0       │[/bold cyan]
        [bold cyan]└──────────┬──────────┘[/bold cyan]
                   [yellow]│[/yellow]
        [yellow]   net1 (10.0.12.0/24)  [/yellow]
                   [yellow]│[/yellow]
        [bold cyan]┌──────────┴──────────┐[/bold cyan]
        [bold cyan]│      router2        │[/bold cyan]
        [bold cyan]│   10.0.12.11        │[/bold cyan]
        [bold cyan]│   10.0.23.10        │[/bold cyan]
        [bold cyan]│   OSPF Area 0       │[/bold cyan]
        [bold cyan]└──────────┬──────────┘[/bold cyan]
                   [yellow]│[/yellow]
        [yellow]   net2 (10.0.23.0/24)  [/yellow]
                   [yellow]│[/yellow]
        [bold green]┌──────────┴──────────┐[/bold green]
        [bold green]│       host          │[/bold green]
        [bold green]│   10.0.23.20        │[/bold green]
        [bold green]└─────────────────────┘[/bold green]
"""

# part of this section has been assisted by AI (Claude)
# ── Helpers ──

def run(cmd):
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return result.returncode, result.stdout, result.stderr

def check(label, ok, detail=""):
    if ok:
        console.print(f"  [bold green][ OK ][/bold green] {label}")
    else:
        console.print(f"  [bold red][FAIL][/bold red] {label}" + (f" — {detail}" if detail else ""))
    return ok

# ── Checks ──

def check_container(name):
    code, out, _ = run(f"docker inspect -f '{{{{.State.Running}}}}' {name} 2>/dev/null")
    running = (code == 0 and "true" in out)
    return check(f"{name} is running", running, "container not found or stopped")

def check_ospf_full(router):
    code, out, _ = run(f'docker exec {router} vtysh -c "show ip ospf neighbor" 2>/dev/null')
    full = "Full" in out
    return check(f"OSPF neighbor Full on {router}", full, "no Full adjacency found")

def check_ping(src, dst, label):
    code, _, _ = run(f"docker exec {src} ping -c 3 -W 2 {dst}")
    return check(f"{label} can reach {dst}", code == 0, "ping failed")

# ── Main ──

def main():
    # Header
    console.print(Panel.fit(
        "[bold white]CS50x – Reproducible Network Lab as Code[/bold white]\n"
        "[dim]Terraform + Docker + FRRouting + OSPF[/dim]",
        border_style="bright_blue",
        padding=(1, 4)
    ))

    # Container visualization Portainer URL
    console.print("\n[turquoise4]Portainer: https://192.168.4.129:9443[/turquoise4]\n")

    # Architecture
    console.print("\n[light_steel_blue1]Architecture[/light_steel_blue1]\n")
    console.print(DIAGRAM)

    # Validation
    console.print("[light_steel_blue1]Validation[/light_steel_blue1]\n")

    results = []
    results.append(check_container("router1"))
    results.append(check_container("router2"))
    results.append(check_container("host"))
    console.print()
    results.append(check_ospf_full("router1"))
    results.append(check_ospf_full("router2"))
    console.print()
    results.append(check_ping("host", "10.0.12.10", "host"))

    # Result
    console.print()
    if all(results):
        console.print(Panel.fit(
            "[bold green]Lab validation: PASSED ✅[/bold green]",
            border_style="green"
        ))
        sys.exit(0)
    else:
        failed = results.count(False)
        console.print(Panel.fit(
            f"[bold red]Lab validation: FAILED ❌ ({failed} check(s) failed)[/bold red]",
            border_style="red"
        ))
        sys.exit(1)

if __name__ == "__main__":
    main()
