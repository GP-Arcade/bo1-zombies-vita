// PERMANENT PERKS - not part of the original game. With modifiers ticked (fs_mods), mods/_stack's maps\_zombiemode_ffotd.gsc
// runs these; without, this mod's own copy of that file calls them directly.

register()
{
	maps\_modstack::add( "_zombiemode_ffotd::main_start", maps\permaperks\_perma::main_start );
	maps\_modstack::add( "_zombiemode_ffotd::main_end", maps\permaperks\_perma::main_end );
}
