// HARMLESS ASTRONAUT MOD - not part of the original game. mods/harmlessastro: Moon's astronaut zombie (astro_zombie)
// ignores gunfire and never hurts the player. The script is maps/harmless/_harmless.gsc, an identical copy in
// mods/harmlessromero and mods/harmlessastro.

register()
{
	maps\_modstack::add( "_zombiemode_ffotd::main_end", ::start );
}


start()
{
	maps\harmless\_harmless::start( "astro" );
}
