#include maps\_utility;
#include common_scripts\utility;

// PERFORMANCE LOCK - not part of the original game. Shared by the SMART DRAW DISTANCE and EFFECTS modifiers (identical
// copy in each). Why it exists: the game applies ux0:data/bo1zombies/settings.txt (the in-game options) AFTER the
// command line, so a setting given on the command line or in a modifier's args is silently replaced by the menu's value
// at every launch (r_zfar, r_vita_clouds, LOD, film...), and the Options menu can change it again during the game.
// This script sets its values from the map script, after all of that, keeps them (checked every 0.5 s) and writes
// what is really in force to games_mp.log, so every run can be verified:
//   BO1_PERFLOCK start map <map> ...        the values found (from settings.txt) and the ones applied
//   BO1_PERFLOCK restored <dvar> <was> -> <value>   something changed a locked value; put back
//   BO1_PERFLOCK status t=<level ms> ...     every 30 s: values in force and what the effects modifier runs
// Locked: r_zfar with SMART DRAW DISTANCE (smartdist 1), chosen by map name. Under the BENCHMARK modifier
// (bench_plan set) nothing is enforced - the benchmark switches the values itself - only logged.

start()
{
	if ( IsDefined( level.perflock_started ) )
	{
		return;
	}
	level.perflock_started = true;
	level thread perflock_main();
}


log( msg )
{
	LogPrint( "BO1_PERFLOCK " + msg + "\n" );
}


// render distance per map (0 = ALL); undefined = the map is not in the table: the menu's value is left alone.
// smartdist_<map> on the command line overrides a map's value (tests).
smart_zfar( map )
{
	v = GetDvar( "smartdist_" + map );
	if ( v != "" )
	{
		return Int( v );
	}
	switch ( map )
	{
	case "zombie_coast":		// Call of the Dead: thick fog already at the spawn; 1000 looks the same as ALL (-42 % draws)
		return 1000;
	case "zombie_theater":		// Kino der Toten: 1500 (-14 % draws, heaviest view -27 %); its light grey fade through the
		return 1500;			// foyer's far walls is made dark by clientscripts/perflock/_smartdist_cl.csc (Vita3K-checked)
	case "zombie_temple":		// Shangri-La: open jungle, the fade shows already at 2000 and the gain is smallest
		return 0;
	}
	return undefined;
}


perflock_main()
{
	map = ToLower( GetDvar( #"mapname" ) );
	smart = GetDvarInt( #"smartdist" );
	bench = GetDvar( #"bench_plan" ) != "";
	found = GetDvar( #"r_zfar" );
	want = undefined;
	if ( smart )
	{
		want = smart_zfar( map );
	}
	desc = "unchanged (not in the table)";
	if ( !smart )
	{
		desc = "unchanged (SMART DRAW DISTANCE off)";
	}
	else if ( IsDefined( want ) )
	{
		desc = "" + want;
	}
	log( "start map " + map + " smartdist " + smart + " r_zfar " + found + " -> " + desc + " fxthin " + GetDvar( #"fxthin" )
		+ " bench " + bench + " | in force from settings.txt: r_vita_clouds " + GetDvar( #"r_vita_clouds" ) + " r_lodScaleRigid "
		+ GetDvar( #"r_lodScaleRigid" ) + " r_lodScaleSkinned " + GetDvar( #"r_lodScaleSkinned" ) + " r_vita_film "
		+ GetDvar( #"r_vita_film" ) + " r_vita_hdmodels " + GetDvar( #"r_vita_hdmodels" ) + " bo1_vita_res " + GetDvar( #"bo1_vita_res" ) );
	if ( IsDefined( want ) )
	{
		SetDvar( "smartdist_value", want );		// (the BENCHMARK mod's fxhw plan reads it)
	}
	if ( IsDefined( want ) && !bench )
	{
		SetDvar( "r_zfar", want );
		log( "applied r_zfar " + GetDvar( #"r_zfar" ) );
	}
	next_status = 0;
	while ( true )
	{
		if ( IsDefined( want ) && !bench && GetDvarFloat( #"r_zfar" ) != want )
		{
			was = GetDvar( #"r_zfar" );
			SetDvar( "r_zfar", want );
			log( "restored r_zfar " + was + " -> " + GetDvar( #"r_zfar" ) );
		}
		if ( GetTime() >= next_status )
		{
			next_status = GetTime() + 30000;
			log( "status t=" + GetTime() + " map " + map + " r_zfar " + GetDvar( #"r_zfar" ) + " fxthin " + GetDvar( #"fxthin" )
				+ " fx: " + GetDvar( #"fxthin_status" ) + " | fade " + GetDvar( #"smartdist_fade_status" ) );
		}
		wait( 0.5 );
	}
}
