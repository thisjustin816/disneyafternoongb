; DuckTales in cartridge RAM, with its color code: three banks, all at $A000. relocation.py describes them and writes the game's part
; (x.asm, y.asm, stubs.asm); hooks.py says where the game calls the color code, and colors.py what the tables hold.
DEF OBT EQU $BF00                 ; X: palette of each sprite tile id
DEF BGT EQU $BE00                 ; Y: palette of each background tile id, for the current scene
DEF QUEUE EQU $BF00               ; Y: like the game's own queue of screen changes, but with the colors
DEF BANKSHADOW EQU $FF93
DEF SHOWN EQU $FFA7               ; which of the three banks is mapped: high RAM that the game does not use
DEF FROM_ROM EQU $8000            ; from an address in the fixed bank, $2000-$3FFF, to the same place in cartridge RAM

SECTION "x",ROMX[$4000],BANK[2]
LOAD "xram",SRAM[$A000],BANK[0]
COMMON:                           ; the same in all three banks (build.py copies it), so it can change the bank
  ds $14,0
  jp vblank
  jp stat
  reti
  ds 2,0
vblank:
  push af
  ldh a,[SHOWN]
  push af
  xor a
  ldh [SHOWN],a
  ld [$4000],a
  call X_0195                     ; its reti allows interrupts again
  pop af
  ldh [SHOWN],a
  ld [$4000],a
  pop af
  ret
; status bar split: scroll for the playfield, written once the last line of the bar is drawn
stat:
  push af
  ldh a,[$ff41]
  bit 2,a
  jr z,.end
  ldh a,[$ffff]
  and $fd
  ldh [$ffff],a
  push hl
  ld a,[$c635]
  sub $10
  ld h,a
  ld a,[$c636]
  ld l,a
.w: ldh a,[$ff41]
  and 3
  jr nz,.w
  ld a,h
  ldh [$ff42],a
  ld a,l
  ldh [$ff43],a
  ldh a,[$ff40]
  and $f7
  ldh [$ff40],a
  pop hl
.end: pop af
  reti
; Map a bank. They keep all registers and flags.
setX:
  push af
  xor a
  jr setY.set
setZ:
  push af
  ld a,2
  jr setY.set
setY:
  push af
  ld a,1
.set: ldh [SHOWN],a
  ld [$4000],a
  pop af
  ret
read_script:                      ; for Y: a = the byte at de, an address in the original fixed bank
  ld a,2
  ldh [SHOWN],a
  ld [$4000],a
  set 7,d
  ld a,[de]
  res 7,d
  jr setY
toX_loaded:
  call setX
  call loaded
  jp setY
toY_fillmap:
  call setY
  call fillmap
  jp setX
toZ_state_starts:
  call setZ
  call state_starts
  jp setX
; When a hit takes the last health, X_11d5 drops its return address and its last "ret" goes to its caller's caller. That has to be .hit, so
; that Y is mapped again.
toX_hit:
  call setX
  call .hit
  jp setY
.hit:
  call X_11d5
  ret
INCLUDE "stubs.asm"
COMMON_END:
INCLUDE "x.asm"
trim: push bc
  push de
  ld a,[$c1a1]
  call thin
  pop de
  pop bc
  ld hl,$c000
  ld a,[$c1a1]
  ret
; The LCD draws ten sprites on a line, the first ones in the list. Where a second sprite makes them more than ten, take it away,
; or it would cost another character a piece. A = end of the list at $C000.
thin:
  cp 11*4
  ret c
  ld d,a
  ld hl,$c003
.o: bit 3,[hl]                    ; only second sprites use video bank 1
  jr z,.next
  push hl
  ld a,l
  sub 3
  ld l,a
  ld e,[hl]
  ld bc,0                         ; sprites on its first line and on its last
  ld l,c
.c: ld a,[hl]
  sub e
  jr c,.above
  cp 8
  jr nc,.n
  inc c
  and a
  jr nz,.n
  inc b
  jr .n
.above: cp $f9
  jr c,.n
  inc b
.n: ld a,l
  add 4
  ld l,a
  cp d
  jr c,.c
  pop hl
  ld a,b
  cp 11
  jr nc,.away
  ld a,c
  cp 11
  jr c,.next
.away: ld a,l
  sub 3
  ld l,a
  ld [hl],0
  add 3
  ld l,a
.next: ld a,l
  add 4
  ld l,a
  cp d
  jr c,.o
  ret
; one sprite part goes into the list: add the palette of its tile
sprite:
  ld a,[de]
  ld e,a
  ld d,HIGH(OBT)
  ld a,[de]
  ld d,a
  bit 7,a
  jr z,.one
  ld a,[$c1a1]
  cp $9c                ; the list holds 40
  jr nc,.one
  add 4
  ld [$c1a1],a
  ld [hl],e             ; the orange part first: it lies on top
  inc l
  ldh a,[$ffa8]
  and $f0
  or $08+1
  ld [hl+],a
  ldh a,[$ffa4]
  ld [hl+],a
  ldh a,[$ffa6]
  ld [hl+],a
.one: ld [hl],e
  inc l
  ldh a,[$ffa8]
  and $f0
  bit 3,d                       ; a gem, which is red in the game's second palette
  jr z,.plain
  res 3,d
  bit 4,a
  jr z,.plain
  ld d,0
.plain: res 7,d
  or d
  ld [hl],a
  ld a,[$c1a1]
  cp $9c
  ret nz
; The list holds 40 sprites and is full: take all second sprites away and close the gaps, or characters that come later would lose
; pieces.
  ld hl,$c000
  ld d,h
  ld e,l
.n: inc l
  inc l
  inc l
  bit 3,[hl]                    ; only second sprites use video bank 1
  jr nz,.next
  dec l
  dec l
  dec l
  REPT 3
    ld a,[hl+]
    ld [de],a
    inc e
  ENDR
  ld a,[hl]
  ld [de],a
  inc e
.next: inc l
  ld a,l
  cp $a0
  jr c,.n
  ld a,e
  sub 4                 ; the game adds the sprite that has just been written
  ld [$c1a1],a
  ret
; one tile set is in (b = its number in the bank, c = its place): colors of its sprites, and redrawn tiles
loaded:
  push bc
  push de
  push hl
  ldh a,[BANKSHADOW]
  push af
  and 3
  swap a
  or b
  ld b,a
  ld a,BANK_T
  ld [$2000],a
  ldh [BANKSHADOW],a
  ldh a,[$ff40]
  add a
  jr c,.sprites
  push bc
  ld hl,T_FIXES
.s: ld a,[hl+]
  and a
  jr z,.fixed
  cp b
  ld a,[hl+]
  ld e,a
  ld a,[hl+]
  jr nz,.s
  ld h,a
  ld l,e
.f: ld a,[hl+]
  ld e,a
  ld a,[hl+]
  ld d,a
  or e
  jr z,.fixed
  srl e                 ; an odd address is in video bank 1
  ld a,0
  rla
  ldh [$ff4f],a
  sla e
  ld b,16
.g: ld a,[hl+]
  ld [de],a
  inc de
  dec b
  jr nz,.g
  xor a
  ldh [$ff4f],a
  jr .f
.fixed: pop bc
.sprites: ld a,c
  cp 4
  jr nc,.done
  ld a,b
  sub $28
  ld h,a
  ld l,0
  srl h
  rr l
  srl h
  rr l
  ld de,T_OBJ
  add hl,de
  ld d,HIGH(OBT)
  xor a
  srl c
  jr nc,.even
  add 8
.even: srl c
  jr nc,.low
  add $80
.low: ld e,a
  ld c,8
.row: ld b,8
.b: ld a,[hl+]
  ld [de],a
  inc e
  dec b
  jr nz,.b
  ld a,e
  add 8
  ld e,a
  dec c
  jr nz,.row
.done: pop af
  ld [$2000],a
  ldh [BANKSHADOW],a
  pop hl
  pop de
  pop bc
  ret
X_END:
  assert X_END <= OBT, "bank X is full"
  ds OBT-@,$d3
  ds $100,0
ENDL

SECTION "y",ROMX[$4000],BANK[3]
LOAD "yram",SRAM[$A000],BANK[1]
  ds COMMON_END-COMMON,0
INCLUDE "y.asm"
scene: db $ff
next: db 0
tail: db 0
; a block was added to the queue of screen changes: if it is for a map, queue its colors too
queued:
  xor a
  ld [de],a
  ld a,c
  ld [$c0a0],a
  push hl
  pop bc                ; the caller's hl
  pop hl
  push hl               ; h = length, bit 7 = a run
  push bc
  ld a,h
  and $7f
  add 3
  ld b,a
  ld a,[$c0a0]
  sub b
  jr nz,.more
  ld hl,QUEUE
  ld a,l
  ld [tail],a
  ld [hl],0
.more: ld a,e
  sub b
  ld e,a
  jr nc,.h
  dec d
.h: ld a,[de]
  cp $98
  jr c,.done
  ld a,[tail]
  ld l,a
  ld h,HIGH(QUEUE)
  ld c,3
.c: ld a,[de]
  inc de
  ld [hl+],a
  dec b
  dec c
  jr nz,.c
.t: ld a,[de]
  inc de
  push hl
  ld l,a
  ld h,HIGH(BGT)
  ld a,[hl]
  pop hl
  ld [hl+],a
  dec b
  jr nz,.t
  ld [hl],b
  ld a,l
  ld [tail],a
.done: pop hl
  xor a
  ld [$c1a0],a
  jp Y_387b
; during VBlank: write the queues
flush:
  ld a,[$c1a0]
  and a
  ret nz
  ld [$c0a0],a
  ldh a,[$ff4f]
  push af
  xor a
  ldh [$ff4f],a
  ld hl,$c0a1
  call blocks
  ld [$c0a1],a
  ld hl,QUEUE
  or [hl]
  jr z,.end
  ld a,1
  ldh [$ff4f],a
  call blocks
  ld [QUEUE],a
.end: pop af
  ldh [$ff4f],a
  ret
.t: ld a,[hl+]
  ld [de],a
  inc de
  dec b
  jr nz,.t
blocks: ld a,[hl+]
  and a
  ret z
  ld d,a
  ld a,[hl+]
  ld e,a
  ld a,[hl+]
  ld b,a
  jr flush.t
; copy bc bytes from hl to de; a copy into a screen map also sets the colors
copy:
  ld a,d
  sub $98
  cp 8
  jr c,.map
.l: ld a,[hl+]
  ld [de],a
  inc de
  dec bc
  ld a,b
  or c
  jr nz,.l
  ret
.map: ld a,[hl+]
  call put
  inc de
  dec bc
  ld a,b
  or c
  jr nz,.map
  ret
put:                    ; tile a at de, with its color; keeps everything but a
  ld [de],a
  push hl
  ld h,HIGH(BGT)
  ld l,a
  ld a,1
  ldh [$ff4f],a
  ld a,[next]           ; title: the copyright rows have a color of their own
  or [hl]
  jr nz,.n
  ld a,d
  cp $9a
  jr nc,.y
  cp $99
  jr nz,.n
  bit 7,e
  jr z,.n
.y: ld a,7
  jr .w
.n: ld a,[hl]
.w: ld [de],a
  xor a
  ldh [$ff4f],a
  pop hl
  ret
; one byte of a repeated run (screen off)
fill:
  push af
  ld a,d
  sub $98
  cp 8
  jr c,.map
  pop af
  ld [de],a
  inc de
  inc c
  ret
.map: pop af
  push af
  call put
  pop af
  inc de
  inc c
  ret
; fill bc map cells with tile d
fillmap:
  ld hl,$9800
.l: ld a,d
  push de
  ld d,h
  ld e,l
  call put
  pop de
  inc hl
  dec bc
  ld a,b
  or c
  jr nz,.l
  ret
clear:
  ld hl,$9800
.l: ld a,$6e
  ld [hl],a
  ld a,1
  ldh [$ff4f],a
  xor a
  ld [hl],a
  ldh [$ff4f],a
  inc hl
  ld a,h
  cp $a0
  jr nz,.l
  ld bc,0
  xor a
  ret
; a list of six tile sets is about to load: which scene is it?
enter:
  push hl
  ld a,h
  cp $7a
  jr nz,.level
  ld a,l
  sub $97
  ld l,$ff
.d: inc l
  sub 6
  jr nc,.d
  ld a,l
  jr .set
.level: ld de,4
  add hl,de
  ld a,[hl]
  sub $38-5
.set: ld [next],a
  pop hl
  ld de,$c1a3
  ret
; the six sets are in: colors of the scene
leave:
  ld a,[next]
  ld hl,scene
  cp [hl]
  jr z,.same
  ld [hl],a
  push bc
  push de
  ld e,a
  ld a,BANK_T
  ld [$2000],a
  ldh [BANKSHADOW],a
  ld a,e
  add HIGH(T_BG)
  ld h,a
  ld l,0
  ld de,BGT
.c: ld a,[hl+]
  ld [de],a
  inc e
  jr nz,.c
  ld a,[scene]
  ld h,a
  ld l,0
  srl h
  rr l
  ld de,T_PAL
  add hl,de
  ldh a,[$ff40]
  add a
  jr nc,.off
.v: ldh a,[$ff44]
  cp 144
  jr nz,.v
.off: ld c,$68
  call pal
  ld c,$6a
  call pal
  ldh a,[$ff40]
  add a
  jr c,.on
  ld hl,$9800
.r: ld d,h
  ld e,l
  ld a,[hl+]
  call put
  ld a,h
  cp $a0
  jr nz,.r
.on: pop de
  pop bc
.same: ld a,1
  ld [$2000],a
  ldh [BANKSHADOW],a
  ret
pal:
  ld a,$80
  ldh [c],a
  inc c
  ld b,64
.l: ld a,[hl+]
  ldh [c],a
  dec b
  jr nz,.l
  ret
Y_END:
  assert Y_END <= BGT, "bank Y is full"
  ds BGT-@,$d3
  ds $100,0
  ds $100,0
ENDL

SECTION "z",ROMX[$4000],BANK[1]
LOAD "zram",SRAM[$A000],BANK[2]
  ds COMMON_END-COMMON,0
INCLUDE "saves.asm"
Z_END:
  ds SCRIPTS+FROM_ROM-@,$d3
INCLUDE "scripts.asm"
SCRIPTS_END:
  assert @ <= SLOT
ENDL

; start.asm goes on here: bank Z goes to cartridge RAM. The loader brings X and Y.
SECTION "boot",ROMX[BOOT],BANK[1]
boot:
  ld a,2
  ld [$4000],a
  ld hl,$4000
  ld de,$a000
  ld bc,SCRIPTS_END-$a000
.c: ld a,[hl+]
  ld [de],a
  inc de
  dec bc
  ld a,b
  or c
  jr nz,.c
  ld a,$80                        ; the game starts by waiting for a line of the LCD
  ldh [$ff40],a
  ret
