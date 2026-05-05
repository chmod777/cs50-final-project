terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {}

# ── Networks ──
resource "docker_network" "net1" {
  name   = "net1"
  driver = "bridge"
  ipam_config {
    subnet  = "10.0.12.0/24"
    gateway = "10.0.12.254"
  }
}

resource "docker_network" "net2" {
  name   = "net2"
  driver = "bridge"
  ipam_config {
    subnet  = "10.0.23.0/24"
    gateway = "10.0.23.254"
  }
}

# ── router1 ──
resource "docker_container" "router1" {
  name  = "router1"
  image = "alpine:latest"

  capabilities {
    add = ["NET_ADMIN", "NET_RAW", "SYS_ADMIN"]
  }

  sysctls = {
    "net.ipv4.ip_forward" = "1"
  }

  networks_advanced {
    name         = docker_network.net1.name
    ipv4_address = "10.0.12.10"
  }

  volumes {
    host_path      = "${path.cwd}/frr/router1"
    container_path = "/etc/frr"
  }

  volumes {
    host_path      = "${path.cwd}/scripts/start-router.sh"
    container_path = "/start-router.sh"
  }

  command = ["/bin/sh", "-c",
    "apk add --no-cache frr && /start-router.sh"
  ]
}

# ── router2 ──
resource "docker_container" "router2" {
  name  = "router2"
  image = "alpine:latest"

  capabilities {
    add = ["NET_ADMIN", "NET_RAW", "SYS_ADMIN"]
  }

  sysctls = {
    "net.ipv4.ip_forward" = "1"
  }

  networks_advanced {
    name         = docker_network.net1.name
    ipv4_address = "10.0.12.11"
  }

  networks_advanced {
    name         = docker_network.net2.name
    ipv4_address = "10.0.23.10"
  }

  volumes {
    host_path      = "${path.cwd}/frr/router2"
    container_path = "/etc/frr"
  }

  volumes {
    host_path      = "${path.cwd}/scripts/start-router.sh"
    container_path = "/start-router.sh"
  }

  command = ["/bin/sh", "-c",
    "apk add --no-cache frr && /start-router.sh"
  ]
}

# ── host ──
resource "docker_container" "host" {
  name  = "host"
  image = "alpine:latest"

  capabilities {
    add = ["NET_ADMIN"]
  }

  networks_advanced {
    name         = docker_network.net2.name
    ipv4_address = "10.0.23.20"
  }

  command = ["/bin/sh", "-c",
    "ip route replace default via 10.0.23.10 2>/dev/null || true && tail -f /dev/null"
  ]
}