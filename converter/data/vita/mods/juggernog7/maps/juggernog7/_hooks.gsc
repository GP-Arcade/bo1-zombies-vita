// JUGGERNOG 7 HITS MOD - not part of the original game. With Juggernog, 7 hits from ordinary zombies before going down.
// The script is maps/zombiehits/_zombiehits.gsc, an identical copy of the one in every zombiehits preset, so this
// modifier works on its own and together with any of them.

register()
{
	maps\_modstack::add( "_zombiemode_ffotd::main_end", ::start );
}


start()
{
	maps\zombiehits\_zombiehits::start_jugg( 7 );
}
