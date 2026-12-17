// HARMLESS ROMERO MOD - not part of the original game. mods/harmlessromero: George A. Romero (Call of the Dead's
// director_zombie) ignores gunfire and never hurts the player. The script is maps/harmless/_harmless.gsc, an identical
// copy in mods/harmlessromero and mods/harmlessastro.

register()
{
	maps\_modstack::add( "_zombiemode_ffotd::main_end", ::start );
}


start()
{
	maps\harmless\_harmless::start( "romero" );
}
