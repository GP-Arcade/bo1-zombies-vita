// FREE ROAM - not part of the original game. Runs maps\freeroam\_freeroam::start() from the shared
// "_zombiemode_ffotd::main_end" hook (mods/_stack, maps\_modstack.gsc), so it runs on every map.

register()
{
	maps\_modstack::add( "_zombiemode_ffotd::main_end", ::start );
}


start()
{
	maps\freeroam\_freeroam::start();
}
