; b = the shades the game asked for: write the palettes if they changed. A palette's colors run from dark to light.
palettes:
  ld a,[scene]
  ld c,a
  ld a,[shown]
  cp c
  jr nz,.new
  ld a,[shownl]
  cp b
  ret z
.new: ld a,b
  ld [shownl],a
  ld a,c
  ld [shown],a
  srl a                           ; 128 bytes a scene
  ld d,a
  ld a,0
  rra
  ld e,a
  ld a,d
  add HIGH(T_PAL)
  ld h,a
  ld a,BANK_T
  ld [$2000],a
FOR V,4                           ; where the color of tile value V is in its palette
  ld a,b
  IF V == 0
  add a
  ELIF V == 2
  rrca
  rrca
  rrca
  ELIF V == 3
  swap a
  rrca
  ELSE
  rrca
  ENDC
  cpl
  and 6
  ld [.v0+(.v1-.v0)*V+2],a
ENDR
  ld c,$68
  ld a,$80
  ldh [c],a
  inc c
  ld a,b
  and a
  jr z,.white
  ld b,8
.b:
.v0: ld a,e
  or 0
  ld l,a
  ld a,[hl+]
  ldh [c],a
  ld a,[hl]
  ldh [c],a
.v1:
  REPT 3
  ld a,e
  or 0
  ld l,a
  ld a,[hl+]
  ldh [c],a
  ld a,[hl]
  ldh [c],a
  ENDR
  ld a,e
  add 8
  ld e,a
  dec b
  jr nz,.b
.obj: ld a,e
  or 64
  ld l,a
  ld c,$6a
  ld a,$80
  ldh [c],a
  inc c
  ld b,8
.o:
  REPT 8
  ld a,[hl+]
  ldh [c],a
  ENDR
  dec b
  jr nz,.o
  scf
  ret
.white: ld b,64
  ld a,$ff
.w: ldh [c],a
  dec b
  jr nz,.w
  jr .obj
