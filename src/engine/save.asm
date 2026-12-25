; A game's save: 256 bytes at SLOT (saves.asm of each game) in cartridge RAM. Bytes 0-1 are "DA", 2-3 the sums of bytes 4-253, then come
; the parts of work RAM listed at PARTS (address, length; a zero ends the list). Byte 254 is $5A when the menu wants the game to go on
; from the save. The menu checks a save the same way (saved in menu.asm).
DEF RESUME EQU SLOT+254
save_put:
  xor a
  ld [SLOT],a                     ; not valid until it is complete
  ld c,a
  call save_move
  call save_sum
  ld hl,SLOT+2
  ld a,e
  ld [hl+],a
  ld [hl],d
  ld l,1
  ld a,"A"
  ld [hl-],a
  ld [hl],"D"
  ret
; Puts the save back if the menu asked for it and it is good; then carry is set.
save_get:
  ld hl,RESUME
  ld a,[hl]
  ld [hl],0
  cp $5a
  jr nz,.no
  call save_sum
  ld hl,SLOT
  ld a,[hl+]
  cp "D"
  jr nz,.no
  ld a,[hl+]
  cp "A"
  jr nz,.no
  ld a,[hl+]
  cp e
  jr nz,.no
  ld a,[hl]
  cp d
  jr nz,.no
  ld c,1
  call save_move
  scf
  ret
.no: and a
  ret
; c = 0: from work RAM to the save, 1: back
save_move:
  ld hl,PARTS
  ld de,SLOT+4
.part: ld a,[hl+]
  ld b,a
  ld a,[hl+]
  or b
  ret z
  push hl
  ld b,[hl]
  dec hl
  ld a,[hl-]
  ld l,[hl]
  ld h,a
.byte: bit 0,c
  jr nz,.back
  ld a,[hl+]
  ld [de],a
  jr .next
.back: ld a,[de]
  ld [hl+],a
.next: inc de
  dec b
  jr nz,.byte
  pop hl
  inc hl
  jr .part
save_sum:                         ; de = the sums
  ld hl,SLOT+4
  ld c,250
  ld de,$1d5a
.b: ld a,[hl+]
  add e
  ld e,a
  xor d
  rlca
  ld d,a
  dec c
  jr nz,.b
  ret
