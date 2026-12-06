#!/bin/sh
set -e
for host in $(cat hosts.txt); do
  rsync -a build/ "$host:/opt/router/"
  ssh "$host" "systemctl restart router"
done
echo "deployed"
