#include maps\_utility;
#include common_scripts\utility;

// MAX ZOMBIES MOD - not part of the original game. Shared by the maxzombies presets (identical copy in each).
// Retail allows 24 zombies alive at once (level.zombie_ai_limit, read by maps\_zombiemode::round_spawning before every
// spawn). This lowers it. Each round still has the same number of zombies in total; fewer are alive at a time, so a
// round lasts a little longer. Why: on the Vita the frame rate in a crowd falls with the number of zombies alive
// (hardware bench run 1, Kino: ~37 fps up to ~12 zombies, ~34 at 16-19, ~29 at 24, CPU saturated from ~16).
// Only lowers the limit, never raises it (maps or other mods that set a lower one keep theirs); rechecked every second
// in case a map script sets it again. Logs "maxzombies: limit 24 -> N" to games_mp.log.

start( limit )
{
	level thread watch( limit );
}

watch( limit )
{
	flag_wait( "all_players_connected" );
	logged = false;
	for ( ;; )
	{
		if ( IsDefined( level.zombie_ai_limit ) && level.zombie_ai_limit > limit )
		{
			if ( !logged )
			{
				LogPrint( "maxzombies: limit " + level.zombie_ai_limit + " -> " + limit + "\n" );
				logged = true;
			}
			level.zombie_ai_limit = limit;
		}
		wait 1;
	}
}
