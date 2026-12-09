// SMART DRAW DISTANCE MOD - not part of the original game. The render distance chosen by map (maps/perflock/_perflock.gsc,
// identical copy in every mod that uses it), kept against settings.txt and the Options menu, logged to games_mp.log.

register()
{
	maps\_modstack::add( "_zombiemode_ffotd::main_end", ::start );
}


start()
{
	maps\perflock\_perflock::start();
}
