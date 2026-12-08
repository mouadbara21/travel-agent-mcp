#!/bin/bash
# Starts the 5 MCP servers in the background. Logs go to logs/<name>.log
mkdir -p logs
for name in travel_search finance weather currency calculator; do
  nohup python servers/${name}_server.py > logs/${name}.log 2>&1 &
  echo "started ${name}_server (pid $!)"
done
sleep 3
echo "Servers running on ports 8001 to 8005"
