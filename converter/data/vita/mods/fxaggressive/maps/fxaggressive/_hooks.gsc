// EFFECTS AGGRESSIVE MOD - not part of the original game. The thinning is client side (clientscripts/fxthin); this only logs what runs (maps/perflock/_perflock.gsc,
// identical copy in every mod that uses it) to games_mp.log.

register()
{
	maps\_modstack::add( "_zombiemode_ffotd::main_end", ::start );
}


start()
{
	maps\perflock\_perflock::start();
}
