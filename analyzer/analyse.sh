#!/bin/sh
# Greenlandic text on stdin -> disambiguated CG analysis (lang-kal) on stdout.
L=/usr/share/giella/kal
kal-tokenise $L/tokeniser-disamb-gt-desc.pmhfst \
  | vislcg3 -g $L/kal-pre1.bin \
  | kal-hybrid-split $L/generator-gt-desc.hfstol \
  | vislcg3 -g $L/kal-pre2.bin \
  | vislcg3 -g $L/disambiguator.bin
