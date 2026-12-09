#include clientscripts\_utility;

// SMART DRAW DISTANCE / EFFECTS modifiers - not part of the original game (identical copy in each of those mods).
// The retail file (common_zombie_patch) has two empty functions; _zombiemode.csc starts main_end as a level thread
// right after _load::main, before the map's own client main fills level.createFXent. This copy only starts the
// effects thinning (inert with fxthin 0) and the smart draw distance's client part (inert without smartdist 1).

main_start()
{
}


main_end()
{
	level thread clientscripts\fxthin\_fxthin::init();
	level thread clientscripts\perflock\_smartdist_cl::init();
}
