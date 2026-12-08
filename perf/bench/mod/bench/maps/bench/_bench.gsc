// BENCHMARK MOD - not part of the original game. A repeatable workload for the BENCH app's frame profiler
// (perf/BENCHMARK_PROTOCOL.md). The engine writes a BO1_FRAMEPERF line every 5 s with the level time; this script
// runs a FIXED TIMELINE in level time, so the analyzer (perf/tools/analyze_perf.py) knows which scene each 5 s
// window belongs to without any marker in the log.
//
// Timeline: T0 = the first multiple of 30 s of level time at least 5 s after the player spawned (normally 30 s).
// Then 3 cycles of 240 s (bench_cycles N on the command line: N cycles; the QUICK presets use 1), each:
//   +0   idle    40 s  spawning off, no zombies, player frozen, the spawn view          (static / idle workload)
//   +40  sweep   60 s  the same, the view turned 60 degrees every 10 s                  (rendering workload)
//   +100 horde   80 s  spawning on, round 15, player frozen in god mode, spawn view     (AI, physics, collision)
//   +180 hordesw 60 s  the horde with the 10 s view turns                               (combined workload)
//   +240 next cycle (zombies removed, spawning off again)
// After the last cycle: BENCH DONE on screen, the player gets the controls back (still in god mode).
// Only functions the retail scripts and this port's other mods already use (sandbox mod: god mode, spawning flag,
// go-to-round, view placement).

#include maps\_utility;
#include common_scripts\utility;
#include maps\_zombiemode_utility;

start()
{
	if ( IsDefined( level.bench_started ) )
	{
		return;
	}
	level.bench_started = true;
	level thread bench_main();
}


bench_log( msg )
{
	LogPrint( "BO1_BENCH " + GetTime() + " " + msg + "\n" );
}


bench_say( msg )
{
	IPrintLnBold( msg );
	bench_log( msg );
}


bench_wait_until( t )
{
	while ( GetTime() < t )
	{
		wait( 0.05 );
	}
}


bench_kill_zombies()
{
	zombies = GetAiSpeciesArray( "axis", "all" );
	if ( !IsDefined( zombies ) )
	{
		return;
	}
	for ( i = 0; i < zombies.size; i++ )
	{
		if ( is_true( zombies[i].ignore_devgui_death ) )
		{
			continue;
		}
		zombies[i] DoDamage( zombies[i].health + 666, zombies[i].origin );
	}
}


// the sandbox mod's go-to-round (sandbox_goto_round), without its wait for a round start
bench_goto_round( target_round )
{
	level.zombie_total = 0;
	maps\_zombiemode::ai_calculate_health( target_round );
	level.round_number = target_round - 1;
	level notify( "kill_round" );
	wait( 1 );
	bench_kill_zombies();
}


// keeps the player in place and looking along yaw (degrees from the spawn view) until level time t_end.
// Sets the view and the position only when they are off (each SetPlayerAngles writes a SetClientViewAngle line to the
// log, 18 a second before 2026-12-08). bench_noop 1 (dvar, may change mid-run, e.g. by bo1_abtest) makes the loop do
// nothing but wait: the modifier-overhead test. The controls stay frozen and god mode stays on either way; in the
// sweep scenes the view then stops turning, so measure bench_noop in idle and horde only.
bench_hold( player, yaw, t_end )
{
	angles = ( level.bench_angles[0], level.bench_angles[1] + yaw, 0 );
	while ( GetTime() < t_end )
	{
		if ( GetDvarInt( #"bench_noop" ) != 1 )
		{
			a = player GetPlayerAngles();
			dy = a[1] - angles[1];
			while ( dy > 180 )
			{
				dy -= 360;
			}
			while ( dy < -180 )
			{
				dy += 360;
			}
			dp = a[0] - angles[0];
			if ( dy > 0.5 || dy < -0.5 || dp > 0.5 || dp < -0.5 )
			{
				player SetPlayerAngles( angles );
			}
			if ( DistanceSquared( player.origin, level.bench_origin ) > 1 )
			{
				player SetOrigin( level.bench_origin );
			}
			if ( player.health < player.maxhealth )
			{
				player.health = player.maxhealth;
			}
		}
		wait( 0.05 );
	}
}


bench_sweep( player, t_start, t_end )
{
	step = 0;
	for ( t = t_start; t < t_end; t += 10000 )
	{
		bench_hold( player, step * 60, t + 10000 );
		step++;
	}
}


bench_main()
{
	flag_wait( "all_players_connected" );
	flag_wait( "all_players_spawned" );
	wait( 1 );

	players = get_players();
	player = players[0];
	level.bench_origin = player.origin;
	level.bench_angles = player GetPlayerAngles();

	cycles = GetDvarInt( #"bench_cycles" );
	if ( cycles < 1 )
	{
		cycles = 3;
	}

	t0 = 30000;
	while ( t0 < GetTime() + 5000 )
	{
		t0 += 30000;
	}
	bench_log( "start t0 " + t0 + " cycles " + cycles + " origin " + level.bench_origin + " angles " + level.bench_angles + " players " + players.size );
	player EnableInvulnerability();
	player FreezeControls( true );
	flag_clear( "spawn_zombies" );
	bench_kill_zombies();
	if ( GetDvar( #"bench_plan" ) == "levers" )
	{
		bench_levers( player, t0 );
		return;
	}
	if ( GetDvar( #"bench_plan" ) == "zlod" )
	{
		bench_zlod( player, t0 );
		return;
	}
	bench_say( "BENCHMARK: do not touch the controls (" + ( cycles * 4 + 1 ) + " min)" );

	for ( cycle = 0; cycle < cycles; cycle++ )
	{
		c = t0 + cycle * 240000;
		bench_hold( player, 0, c );

		bench_say( "BENCH cycle " + ( cycle + 1 ) + "/" + cycles + ": idle" );
		flag_clear( "spawn_zombies" );
		bench_kill_zombies();
		bench_hold( player, 0, c + 40000 );

		bench_say( "BENCH cycle " + ( cycle + 1 ) + "/" + cycles + ": view sweep" );
		bench_sweep( player, c + 40000, c + 100000 );

		bench_say( "BENCH cycle " + ( cycle + 1 ) + "/" + cycles + ": horde" );
		flag_set( "spawn_zombies" );
		level thread bench_goto_round( 15 );
		bench_hold( player, 0, c + 180000 );
		bench_log( "round " + level.round_number );

		bench_say( "BENCH cycle " + ( cycle + 1 ) + "/" + cycles + ": horde + view sweep" );
		bench_sweep( player, c + 180000, c + 240000 );
	}

	bench_finish( player );
}


// End of every plan. bench_quit 1 (Vita3K checks only) quits the game 5 s later through the engine's own command
// path (bo1_abtest runs console commands), so the engine's quit-time reports (BO1_SCRPROF, the script profiler) are
// written; on the Vita the player quits by hand as before.
bench_finish( player )
{
	flag_clear( "spawn_zombies" );
	bench_kill_zombies();
	player FreezeControls( false );
	bench_say( "BENCH DONE - quit the game (the log is in ux0:data/bo1zombies)" );
	if ( GetDvar( #"bench_quit" ) == "1" )
	{
		wait( 5 );
		SetDvar( "bo1_abtest", "quit|quit" );
	}
}


// ---------------------------------------------------------------------------------------------------------------
// LEVER SCHEDULE (bench_plan levers, 2026-12-08): runtime settings tested one after another, each in the scene it is
// meant to help, with the engine's own A/B switch. For each block the script writes bo1_abtest
// "<dvar> <A>,<dvar>|<dvar> <B>,<dvar>" (the bare dvar name makes the engine print its current value, so the log shows
// the value that was really in force); the engine switches every 5 s window and logs BO1_ABTEST with the commands,
// so the analyzer can tell lever and side of every window without any marker. At the end of a block the A/B stops
// and the dvar is set back to A. Blocks: idle (GPU-bound) then, once the horde is at full size, the CPU-bound horde.
// r_vita_shadows was tried here and removed: no shadow map is ever created on Kino (no "gxm: shadow map" line in any
// Vita or Vita3K log, nothing in the shadow-map debug view), so it has nothing to switch.
// Only dvars the engine reads every frame belong here (METHODOLOGY.md, EXPERIMENT_CATALOG.md).

bench_lever_block( player, dvar, a, b, secs )
{
	SetDvar( "bo1_abtest", dvar + " " + a + "," + dvar + "|" + dvar + " " + b + "," + dvar );
	bench_hold( player, 0, GetTime() + secs * 1000 );
	SetDvar( "bo1_abtest", "" );
	SetDvar( dvar, a );
	bench_hold( player, 0, GetTime() + 5000 );
}


bench_zombie_count()
{
	zombies = GetAiSpeciesArray( "axis", "all" );
	if ( !IsDefined( zombies ) )
	{
		return 0;
	}
	return zombies.size;
}


bench_levers( player, t0 )
{
	bench_say( "BENCHMARK LEVERS: do not touch the controls (about 7 min)" );
	bench_hold( player, 0, t0 );

	bench_say( "LEVERS: idle" );
	flag_clear( "spawn_zombies" );
	bench_kill_zombies();
	bench_hold( player, 0, GetTime() + 5000 );
	bench_lever_block( player, "r_vita_midflush", "128", "0", 60 );
	bench_lever_block( player, "r_vita_film", GetDvar( #"r_vita_film" ), "1", 60 );

	bench_say( "LEVERS: horde" );
	flag_set( "spawn_zombies" );
	level thread bench_goto_round( 15 );
	t_end = GetTime() + 120000;
	while ( bench_zombie_count() < 22 && GetTime() < t_end )
	{
		bench_hold( player, 0, GetTime() + 1000 );
	}
	bench_hold( player, 0, GetTime() + 10000 );
	bench_lever_block( player, "bo1_mod_ailod", "0", "1", 60 );
	bench_lever_block( player, "r_vita_midflush", "128", "0", 60 );

	bench_finish( player );
}


// ---------------------------------------------------------------------------------------------------------------
// ZOMBIE LOD PLAN (bench_plan zlod, 2026-12-08): does drawing the zombies with fewer triangles help the full horde?
// The converted zombies already start at the PC game's LOD 1 (the converter leaves out every non-first-person LOD 0).
// r_lodScaleSkinned (written by the in-game LOD setting, read every frame) moves skinned models - the zombies - to their
// lower LODs at shorter distances; nothing else changes. Vita3K scan of the full Kino horde (heaviest-frame counters,
// 2026-12-08): scale 1, 2 and 4 draw the zombies identically (~39k triangles, all within their first LOD's distance
// in this scene), 8 halves them (~21k: body 1352 -> 662, head 527 -> 287 triangles), 16 cuts them to ~8.5k.
// Once the horde is full: r_lodScaleSkinned <yours> / 8 switched every 5 s for 120 s, then <yours> / 16 for 60 s.
// (bo1_minlod was tried too: switching it mid-run changed no triangle count, so it is not used.)
// bench_zlod_scan 1 (Vita3K only) instead steps through scale 1, 2, 4, 8, 16, 64 for 20 s each.
bench_zlod( player, t0 )
{
	bench_say( "BENCHMARK ZOMBIE LOD: do not touch the controls (about 6 min)" );
	bench_hold( player, 0, t0 );
	bench_say( "ZLOD: horde" );
	flag_set( "spawn_zombies" );
	level thread bench_goto_round( 15 );
	t_end = GetTime() + 120000;
	while ( bench_zombie_count() < 22 && GetTime() < t_end )
	{
		bench_hold( player, 0, GetTime() + 1000 );
	}
	bench_hold( player, 0, GetTime() + 10000 );
	yours = GetDvar( #"r_lodScaleSkinned" );
	if ( GetDvar( #"bench_zlod_scan" ) == "1" )
	{
		scales = [];
		scales[0] = "1";
		scales[1] = "2";
		scales[2] = "4";
		scales[3] = "8";
		scales[4] = "16";
		scales[5] = "64";
		for ( i = 0; i < scales.size; i++ )
		{
			SetDvar( "bo1_abtest", "r_lodScaleSkinned " + scales[i] + ",r_lodScaleSkinned|r_lodScaleSkinned " + scales[i] + ",r_lodScaleSkinned" );
			bench_log( "zlod scan r_lodScaleSkinned " + scales[i] + " zombies " + bench_zombie_count() );
			bench_hold( player, 0, GetTime() + 20000 );
		}
		SetDvar( "bo1_abtest", "" );
		SetDvar( "r_lodScaleSkinned", yours );
		bench_hold( player, 0, GetTime() + 5000 );
	}
	else
	{
		bench_lever_block( player, "r_lodScaleSkinned", yours, "8", 120 );
		bench_lever_block( player, "r_lodScaleSkinned", yours, "16", 60 );
	}
	bench_finish( player );
}
