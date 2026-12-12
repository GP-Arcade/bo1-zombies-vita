// CAMO TEST - not part of the original game. Runs maps\camotest\_camotest::start() from the shared
// "_zombiemode_ffotd::main_end" hook (mods/_stack, maps\_modstack.gsc).

register()
{
	maps\_modstack::add( "_zombiemode_ffotd::main_end", ::start );
}


start()
{
	maps\camotest\_camotest::start();
}
