; Starts DuckTales: double speed, its color code in cartridge RAM bank 2, and empty white video memory.
SECTION "start",ROMX[START],BANK[1]
boot:
  ld sp,$dfe0
  ld a,$0a
  ld [$0000],a
  ld a,2
  ld [$4000],a
  ldh a,[$ff4d]
  add a
  jr c,.fast
  ld a,1
  ldh [$ff4d],a
  xor a
  ldh [$ffff],a
  ldh [$ff0f],a
  ld a,$30
  ldh [$ff00],a
  stop
.fast:
  ldh a,[$ff44]
  cp 145
  jr nz,.fast
  xor a
  ldh [$ff40],a
  ld hl,$4000
  ld de,$a000
  ld bc,CODE_END
.c:
  ld a,[hl+]
  ld [de],a
  inc de
  dec bc
  ld a,b
  or c
  jr nz,.c
.z:
  xor a
  ld [de],a
  inc de
  ld a,d
  cp $bd                          ; the save starts here
  jr nz,.z
  ld a,1
  ldh [$ff4f],a
  ld hl,$8000
.v:
  xor a
  ld [hl+],a
  bit 5,h
  jr z,.v
  ldh [$ff4f],a
  ld a,$80
  ldh [$ff68],a
  ldh [$ff6a],a
  ld b,64
  ld a,$ff
.p:
  ldh [$ff69],a
  ldh [$ff6b],a
  dec b
  jr nz,.p
  ld a,$80
  ldh [$ff40],a
  jp play
