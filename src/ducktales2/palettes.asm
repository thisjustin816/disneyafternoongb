; b = the shades the game asked for: write the palettes if they changed
palettes:
  ld c,3                          ; how far the darkest shade has faded
.s: ld a,b
  and 3
  cp c
  jr z,.got
  ld a,b
  rrca
  rrca
  and 3
  cp c
  jr z,.got
  ld a,b
  swap a
  and 3
  cp c
  jr z,.got
  ld a,b
  rlca
  rlca
  and 3
  cp c
  jr z,.got
  dec c
  jr nz,.s
.got: ld a,3
  sub c
  ld c,a
  ld hl,shownl
  ld a,[scene]
  ld b,a
  ld a,[shown]
  cp b
  jr nz,.new
  ld a,[hl]
  cp c
  ret z
.new: ld [hl],c
  ld a,b
  ld [shown],a
  ld a,c                          ; 256 bytes a scene, 64 a level
  rrca
  rrca
  ld e,a
  ld a,BANK_T
  ld [$2000],a
  ld a,b
  add LOW(SPRITE_PAGES)
  ld l,a
  ld a,HIGH(SPRITE_PAGES)
  adc 0
  ld h,a
  ld d,[hl]
  ld a,b
  add HIGH(T_PAL)
  ld h,a
  ld l,e
  ld c,$68
  call .half
  ld h,d
  ld l,e
  ld c,$6a
.half: ld a,$80
  ldh [c],a
  inc c
  ld b,8
.b:
  REPT 8
  ld a,[hl+]
  ldh [c],a
  ENDR
  dec b
  jr nz,.b
  scf
  ret
