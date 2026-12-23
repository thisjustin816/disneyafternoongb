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
  ld h,b                          ; 512 bytes a scene, 128 a level
  sla h
  ld a,c
  srl a
  ld l,0
  rr l
  add h
  add HIGH(T_PAL)
  ld h,a
  ld a,BANK_T
  ld [$2000],a
  ld c,$68
  call .half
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
