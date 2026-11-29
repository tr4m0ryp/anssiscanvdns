#!/bin/sh
# DNS-over-TLS (RFC 7858) on TCP 853, the protocol behind Android's
# Private DNS setting. dnsdist terminates TLS with Caddy's certificate for
# DOT_HOST and hands every query to the same dnsmasq that DoH uses, so the
# blocks and rewrites are identical. dnsdist rather than a plain TLS tunnel:
# it multiplexes many long-lived phone connections onto a few pooled ones to
# dnsmasq, which forks per TCP connection and caps them at 20.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
. "$HERE/env.sh"

sh "$HERE/dot-conf.sh"

if command -v ufw >/dev/null && ufw status | grep -q active; then
  ufw allow 853/tcp comment anssiscanvdns-dot >/dev/null
fi
systemctl enable dnsdist anssis-dot-cert.path anssis-dot-cert.timer >/dev/null 2>&1
systemctl start anssis-dot-cert.path anssis-dot-cert.timer
# Copies the certificate and (re)starts dnsdist when it changed.
sh "$HERE/dot-cert.sh"
