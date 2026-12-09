# Minimal vitaGL project -> VPK.   . $TC/env.sh && make            (make VGL=$VGL_FAST to link the speedhack vitaGL)
TITLE_ID ?= TMPL00001
TITLE    ?= Vita Template
NAME     := template
CC       := arm-vita-eabi-gcc
VGL      ?=
CFLAGS   := -std=gnu11 -O2 -g -Wall -Wextra
LDFLAGS  := -Wl,-q $(if $(VGL),-L$(VGL))
LIBS     := -lvitaGL -lstdc++ -lvitashark -lmathneon -lSceShaccCg_stub_weak -lSceKernelDmacMgr_stub -lSceGxm_stub \
            -lSceAppMgr_stub -lSceCommonDialog_stub -lSceSysmodule_stub -lSceLibKernel_stub -lm -lSceDisplay_stub -lSceCtrl_stub \
            -lSceSysmem_stub -lSceProcessmgr_stub -lSceIofilemgr_stub -lScePower_stub
all: $(NAME).vpk
build/$(NAME).elf: src/main.c
	@mkdir -p build
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LIBS)
build/eboot.bin: build/$(NAME).elf
	arm-vita-eabi-strip -g $< -o build/$(NAME)_stripped.elf
	vita-elf-create build/$(NAME)_stripped.elf build/$(NAME).velf
	vita-make-fself -s build/$(NAME).velf $@
build/param.sfo:
	@mkdir -p build
	vita-mksfoex -s TITLE_ID=$(TITLE_ID) -s APP_VER=01.00 -d ATTRIBUTE2=12 "$(TITLE)" $@
$(NAME).vpk: build/eboot.bin build/param.sfo
	vita-pack-vpk -s build/param.sfo -b build/eboot.bin $@
	@ls -l $@
clean:
	rm -rf build $(NAME).vpk
.PHONY: all clean
