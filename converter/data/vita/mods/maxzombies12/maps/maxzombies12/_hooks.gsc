// MAX ZOMBIES MOD - not part of the original game. Preset of mods/maxzombies12: at most 12 zombies alive at once
// (retail 24). The script is maps/maxzombies/_maxzombies.gsc, an identical copy in every maxzombies preset.

register()
{
	maps\_modstack::add( "_zombiemode_ffotd::main_end", ::start );
}


start()
{
	maps\maxzombies\_maxzombies::start( 12 );
}
