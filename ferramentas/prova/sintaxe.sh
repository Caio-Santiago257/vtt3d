#!/bin/sh
# confere a sintaxe de todos os módulos do jogo como ES modules (node --check em .js trata como CommonJS)
cd "$(dirname "$0")/../.." || exit 1; ok=0
for f in public/js/*.js public/js/magias/*.js; do cp "$f" /tmp/_chk.mjs; node --check /tmp/_chk.mjs 2>/tmp/_chk.err || { echo "ERRO $f"; head -5 /tmp/_chk.err; ok=1; }; done
node --check server.js || ok=1
[ $ok = 0 ] && echo "sintaxe ok"; exit $ok
