// FS_MODS BASE - not part of the original game. Run by the engine after the level main only when +set bo1_mod_zones
// loaded zombie_theater.ff (Scr_LoadLevel, g_modZoneLevelScripts). Each stacked mod registers what it starts here in its
// maps\<name>\_hooks.gsc: maps\_modstack::add( "mod_zones/zombie_theater::main", <func> ) (see maps\_modenemy.gsc).
// Kino der Toten's zone brings the hellhound (aitype zombie_dog, model zombie_wolf, its effects) to a map without
// dogs (mods/hellhounds on Ascension, with maps\zombie_cosmodrome.zombie_theater.ents for the spawner).

main()
{
	maps\_modstack::run( "mod_zones/zombie_theater::main" );
}
