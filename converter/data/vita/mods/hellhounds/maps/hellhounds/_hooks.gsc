// HELLHOUNDS MOD - not part of the original game. Ascension (zombie_cosmodrome) with dog rounds instead of monkey rounds.
// Loaded with +set fs_mods "... hellhounds" and +set bo1_mod_zones zombie_theater (vita_mod.txt args): Kino's zone brings
// the hellhound; mods/_stack/maps/mod_zones/zombie_theater.gsc runs the hook below once that zone is loaded, so nothing
// here links the dog scripts without it (and without the zone the map stays retail, monkeys included).

register()
{
	maps\_modstack::add( "mod_zones/zombie_theater::main", maps\hellhounds\_hellhounds::main );
}
