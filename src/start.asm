; Before a relocated game's color code starts: double speed, and empty white video memory. The loader calls this with interrupts off.
SECTION "start",ROMX[START],BANK[1]
start:
  xor a
  ldh [$ffff],a
  ldh a,[$ff4d]
  add a
  jr c,.fast
  ld a,$30
  ldh [$ff00],a
  ld a,1
  ldh [$ff4d],a
  xor a
  ldh [$ff0f],a
  stop
.fast: ldh a,[$ff44]
  cp 145
  jr nz,.fast
  xor a
  ldh [$ff40],a
  ld a,1
  ldh [$ff4f],a
  ld hl,$8000
.v: xor a
  ld [hl+],a
  bit 5,h
  jr z,.v
  ldh [$ff4f],a
  ld a,$80
  ldh [$ff68],a
  ldh [$ff6a],a
  ld b,64
  ld a,$ff
.p: ldh [$ff69],a
  ldh [$ff6b],a
  dec b
  jr nz,.p
  ld a,$0a
  ld [$0000],a
  jp BOOT
