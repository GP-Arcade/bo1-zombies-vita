// ZOMBIE HITS MOD - not part of the original game. Preset of mods/zombiehits2: 2 hits from ordinary zombies before going
// down. The script is maps/zombiehits/_zombiehits.gsc, an identical copy in every zombiehits preset.

register()
{
	maps\_modstack::add( "_zombiemode_ffotd::main_end", ::start );
}


start()
{
	maps\zombiehits\_zombiehits::start( 2 );
}
