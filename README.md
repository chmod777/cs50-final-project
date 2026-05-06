# Reproducible Network Lab as Code

#### Video Demo: [<URL HERE>](https://youtu.be/AYrOC-2A8aE)

#### Description:

This project is the CS50x 2026 final project by **[Hassen SIAD]** (GitHub: **[https://github.com/chmod777]** / edX: **[hassensiad]**), from **[Nice, FRANCE]**.

It demonstrates that a real network infrastructure using dynamic routing can be fully deployed, validated, and destroyed using Infrastructure as Code, leveraging Docker containers to overcome hardware virtualization constraints on Apple Silicon ARM64.

The entire lab — networks, routers, routing protocol — is described in code, deployed in a single command, validated automatically by a Python script, and cleaned up without leaving any trace on the system.

---

## What this project does

Most networking tutorials rely on manual commands typed one by one into a terminal. This project takes the opposite approach: every element of the infrastructure is declared in code. Two routers running the FRRouting suite exchange routes dynamically using OSPFv2. A third container acts as an end host with no knowledge of the remote network at boot — it learns the route exclusively through OSPF advertisements. The entire lifecycle (creation, validation, destruction) is automated.

The key question the project answers is: can a real, self-healing network be born and die entirely from code, with zero manual intervention? The answer demonstrated here is yes.

---

## Architecture

```
        ┌─────────────────────┐
        │      router1        │
        │   10.0.12.10        │
        │   OSPF Area 0       │
        └──────────┬──────────┘
                   │
        net1 (10.0.12.0/24)
                   │
        ┌──────────┴──────────┐
        │      router2        │
        │   10.0.12.11        │
        │   10.0.23.10        │
        │   OSPF Area 0       │
        └──────────┬──────────┘
                   │
        net2 (10.0.23.0/24)
                   │
        ┌──────────┴──────────┐
        │       host          │
        │   10.0.23.20        │
        └─────────────────────┘
```

| Node    | Image              | Role        | Networks    |
| ------- | ------------------ | ----------- | ----------- |
| router1 | Alpine + FRRouting | OSPF router | net1        |
| router2 | Alpine + FRRouting | OSPF relay  | net1 + net2 |
| host    | Alpine             | End client  | net2        |

---

## Technology Stack

| Tool                     | Role                                           |
| ------------------------ | ---------------------------------------------- |
| **Terraform**            | Orchestrates the full infrastructure lifecycle |
| **Docker**               | Provides isolated network containers on ARM64  |
| **Alpine Linux**         | Lightweight base image for all nodes           |
| **FRRouting (FRR 10.5)** | Implements OSPFv2 dynamic routing              |
| **Python 3 + Rich**      | Automated validation with visual output        |

---

## Project Structure and Files

```
network-lab/
├── main.tf                  # Infrastructure as Code — networks + containers
├── verify_lab.py            # Automated validation script
├── frr/
│   ├── router1/
│   │   ├── frr.conf         # OSPF configuration for router1
│   │   └── daemons          # FRR daemons activation
│   └── router2/
│       ├── frr.conf         # OSPF configuration for router2
│       └── daemons          # FRR daemons activation
└── scripts/
    └── start-router.sh      # FRR startup script (mgmtd → zebra → ospfd)
```

### `main.tf`

This is the core file of the project. It uses the Terraform Docker provider to declare two isolated bridge networks (`net1` and `net2`), three Alpine Linux containers, custom static IP addresses, Linux capabilities (`NET_ADMIN`, `NET_RAW`, `SYS_ADMIN`), kernel parameters (`net.ipv4.ip_forward`) injected at container startup via the `sysctls` block, and volume mounts to inject FRR configuration files into each router container.

### `frr/router1/frr.conf` and `frr/router2/frr.conf`

These files configure OSPFv2 on each router using FRRouting's configuration syntax. `router1` announces the `10.0.12.0/24` network. `router2` announces both `10.0.12.0/24` and `10.0.23.0/24`, acting as the relay between the two segments. Both files use `frr version 10.5` to match the exact version installed by Alpine's package manager.

### `frr/router1/daemons` and `frr/router2/daemons`

These files tell FRR which daemons to activate. Only `zebra` (the routing manager) and `ospfd` (the OSPF daemon) are enabled, keeping the footprint minimal.

### `scripts/start-router.sh`

FRR 10.x introduced a mandatory management daemon called `mgmtd`. This script launches the three daemons in the correct dependency order — `mgmtd` first, then `zebra`, then `ospfd` — with appropriate sleep intervals between each. Without this ordering, zebra logs errors about closed connections to the management layer. The script also creates the required runtime directories and sets ownership to the `frr` user.

### `verify_lab.py`

The validation script uses the Python `rich` library to display a visual architecture diagram of the lab, then runs six automated checks: whether each of the three containers is running, whether OSPF adjacency has reached the `Full` state on both routers, and whether `host` can successfully ping `router1` across two network segments. The script exits with code 0 on full success and code 1 on any failure, making it suitable for integration into a CI pipeline.

---

## Design Choices

### Why Docker instead of VMs?

Apple Silicon (M4/ARM64) does not support nested virtualization inside VMware Fusion. Rather than requiring specific hardware, Docker containers with custom bridge networks provide the same network isolation and routing capabilities on any machine. This is a standard real-world engineering adaptation when hardware constraints prevent the ideal solution.

### Why OSPF instead of static routes?

Static routes would make the networking aspect trivial. OSPF forces the containers to discover each other dynamically — the `host` node has no knowledge of `router1`'s network at boot. It learns the route exclusively through OSPF advertisements relayed by `router2`. Removing `router2` from the lab would cause `host` to lose reachability to `router1` automatically, demonstrating a real self-healing network behavior that static routes cannot provide.

### Why FRRouting?

FRR is the industry-standard open-source routing suite, used in production by major cloud providers and network vendors. It implements OSPFv2 faithfully, making this lab pedagogically relevant beyond the scope of CS50x.

### Why mgmtd + zebra + ospfd as separate processes?

FRR 10.x introduced a mandatory management daemon (`mgmtd`). Launching daemons individually in the correct order via `start-router.sh` mimics what a proper init system does in a full OS, and makes the startup sequence transparent and debuggable — a deliberate choice over using the opaque `frrinit.sh` wrapper which is not reliably present on Alpine.

### Why Rich for the Python script?

`verify_lab.py` is both a functional test tool and the visual centerpiece of the project demo. Using `rich` makes the output immediately readable during the video presentation, while keeping the code simple and the only external dependency a single pip install.

### Why `sysctls` in Terraform instead of `sysctl` in the shell command?

Docker mounts `/proc/sys` as read-only inside containers by default. Calling `sysctl -w net.ipv4.ip_forward=1` from within a running container fails with a `Read-only file system` error. The correct approach is to pass the kernel parameter at container creation time via the `sysctls` block in Terraform, which Docker applies before the container process starts.

---

## Prerequisites

- Ubuntu 24.04 (tested on ARM64 VM under VMware Fusion on Apple M4)
- Docker Engine
- Terraform ≥ 1.0
- Python 3

```bash
pip3 install rich --break-system-packages
```

---

## Usage

```bash
# Initialize Terraform providers
terraform init

# Deploy the entire lab
terraform apply -auto-approve

# Validate the lab
python3 verify_lab.py

# Destroy everything cleanly
terraform destroy -auto-approve
```

---

## What is validated

| Check                | What it proves                                        |
| -------------------- | ----------------------------------------------------- |
| Containers running   | Terraform deployed infrastructure successfully        |
| OSPF Full on router1 | Dynamic routing adjacency established                 |
| OSPF Full on router2 | Bidirectional adjacency confirmed                     |
| host reaches router1 | Route was learned via OSPF, not configured statically |

---

## Acknowledgements

This project was built with assistance from Claude (Anthropic) as an AI pair-programming tool, in accordance with CS50x 2026 academic honesty policy which permits AI tool usage provided the essence of the work remains the student's own. All architectural decisions, debugging, and conceptual understanding are the author's.

- [CS50x](https://cs50.harvard.edu/x/) — Harvard / edX
- [FRRouting project](https://frrouting.org/)
- [Terraform Docker Provider](https://registry.terraform.io/providers/kreuzwerker/docker/latest)
- [Rich — Python terminal formatting](https://github.com/Textualize/rich)
