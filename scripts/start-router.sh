#!/bin/sh
echo "=== Preparing FRR ==="
mkdir -p /var/run/frr /var/log/frr
chown -R frr:frr /var/run/frr /var/log/frr /etc/frr

echo "=== Starting mgmtd ==="
/usr/lib/frr/mgmtd -f /etc/frr/frr.conf --log stdout &
sleep 2

echo "=== Starting zebra ==="
/usr/lib/frr/zebra -f /etc/frr/frr.conf --log stdout &
sleep 2

echo "=== Starting ospfd ==="
/usr/lib/frr/ospfd -f /etc/frr/frr.conf --log stdout &
sleep 2

echo "=== FRR processes ==="
ps aux | grep -E "zebra|ospfd|mgmtd"
echo "=== Keeping container alive ==="
tail -f /dev/null
