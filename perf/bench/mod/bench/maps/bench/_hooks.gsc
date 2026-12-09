// BENCHMARK MOD - not part of the original game. Performance capture scenario for the BENCH app (perf/).
// The script is maps/bench/_bench.gsc.

register()
{
	maps\_modstack::add( "_zombiemode_ffotd::main_end", maps\bench\_bench::start );
}
