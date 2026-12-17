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


bench_never_out_of_area()
{
	return false;
}


bench_log_deaths( player )
{
	player endon( "disconnect" );
	while ( true )
	{
		player waittill( "damage", amount, attacker, dir, point, mod );
		bench_log( "player damage " + amount + " " + mod + " health " + player.health );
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
	// the out-of-playable-area check (_zombiemode.gsc, on Ascension and later maps) kills a player it finds outside
	// every zone volume; the frozen player at Ascension's spawn was killed ~35 s in (game over, fast restart, 2026-12-09)
	level.player_out_of_playable_area_monitor_callback = ::bench_never_out_of_area;
	player notify( "stop_player_out_of_playable_area_monitor" );
	level thread bench_log_deaths( player );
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
	if ( GetDvar( #"bench_plan" ) == "cull" )
	{
		bench_cull( player, t0 );
		return;
	}
	if ( GetDvar( #"bench_plan" ) == "fxhw" )
	{
		bench_fxhw( player, t0 );
		return;
	}
	if ( GetDvar( #"bench_plan" ) == "lshots" )
	{
		bench_lshots( player, t0 );
		return;
	}
	if ( GetDvar( #"bench_plan" ) == "lighthw" )
	{
		bench_lighthw( player, t0 );
		return;
	}
	if ( GetDvar( #"bench_plan" ) == "cullhw" )
	{
		bench_cullhw( player, t0 );
		return;
	}
	if ( GetDvar( #"bench_plan" ) == "optall" )
	{
		bench_optall( player, t0 );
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
// r_vita_shadows was tried here and removed: with HD MODE off no shadow map is created on Kino (no "gxm: shadow map"
// line in any of these runs), so it has nothing to switch. With HD MODE on it does (bench_plan lighthw).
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


// ---------------------------------------------------------------------------------------------------------------
// CULLING SCAN (bench_plan cull, 2026-12-09, Vita3K counting run): how many draws and triangles each culling / LOD /
// draw-distance setting removes, measured with the engine's heaviest-frame census (BO1_HEAVYFRAME) and per-window
// counters, not with frame times. No zombies; the player frozen at the spawn point. Every step: the setting applied
// with bo1_abtest (the same commands on both sides, so it holds for the whole step; the bare dvar name echoes the value
// in force), one window to settle, then a full turn of bench_cull_views (default 6) views, each held 11 s of level
// time, then the values restored for 5 s. Each view is logged (games_mp.log: "BO1_BENCH <level time> cull view <step>
// <view> <yaw>" and "cull viewend"), so the analyzer (perf/tools/cull_scan.py) uses only the 5 s engine windows that lie
// wholly inside one view (at least one per view, whatever the frame rate).
// bench_cull_steps (dvar) replaces the default list: steps separated by '#', each "dvar value,dvar value,...";
// "short" = the list used on the other maps.
bench_cull_default_steps()
{
	s = "base";
	s += "#r_zfar 3000#r_zfar 2000#r_zfar 1500#r_zfar 1000#r_zfar 700";
	s += "#r_lodScaleRigid 2#r_lodScaleRigid 4#r_lodScaleRigid 8";
	s += "#r_portalMinClipArea 0.05#r_portalMinClipArea 0.1";
	s += "#r_vita_clouds 0#r_dlightLimit 0#r_drawDynEnts 0#r_drawSModels 0#r_drawBModels 0#r_drawXModels 0";
	s += "#base";
	return s;
}


bench_cull_cmds( pairs )
{
	cmds = "";
	for ( i = 0; i < pairs.size; i++ )
	{
		kv = StrTok( pairs[i], " " );
		if ( cmds != "" )
		{
			cmds += ";";
		}
		if ( kv.size > 1 )
		{
			cmds += kv[0] + " " + kv[1] + ";";
		}
		cmds += kv[0];
	}
	return cmds;
}


// Moon's No Man's Land spawns zombies whatever the spawning flag says: the scan keeps the map empty
bench_cull_keep_clear()
{
	while ( true )
	{
		flag_clear( "spawn_zombies" );
		bench_kill_zombies();
		wait( 0.5 );
	}
}


bench_cull( player, t0 )
{
	steps_s = GetDvar( #"bench_cull_steps" );
	if ( steps_s == "short" )
	{
		steps_s = "base#r_zfar 3000#r_zfar 2000#r_zfar 1500#r_zfar 1000#r_lodScaleRigid 4#r_vita_clouds 0#fx_draw 0#r_drawSModels 0#base";
	}
	if ( steps_s == "zfarshots" )
	{
		steps_s = "base#r_zfar 2000#r_zfar 1500#r_zfar 1000";
	}
	if ( steps_s == "fxcat" )
	{
		// EFFECTS modifier categories (2026-12-09): every managed ambient effect off, then one category at a time
		steps_s = "base#fxthin 199#fxthin 101#fxthin 102#fxthin 103#fxthin 104#fxthin 105#fxthin 106#fxthin 107#fxthin 108#fxthin 109#fxthin 110#fx_draw 0#base";
	}
	if ( steps_s == "fxlvl" )
	{
		// EFFECTS levels: original, moderate, aggressive, every effect hidden (bound)
		steps_s = "base#fxthin 1#fxthin 2#fx_draw 0#fxthin 0#base";
	}
	if ( steps_s == "kinovis" )
	{
		// EFFECTS levels and SMART DRAW DISTANCE on Kino: render distance 2000 / 1500 with the dark fade (smartdist 1),
		// 1500 with the map's own grey (64), 1500 without the fade (r_vita_distfog 0)
		steps_s = "base#fxthin 1#fxthin 2#r_zfar 2000#r_zfar 1500#r_zfar 1500,smartdist_fade_pct 64#r_zfar 1500,r_vita_distfog 0#fx_draw 0#base";
	}
	if ( steps_s == "mapvis" )
	{
		// EFFECTS levels on any map, with the static-model and render-distance bounds
		steps_s = "base#fxthin 1#fxthin 2#fxthin 199#fx_draw 0#r_drawSModels 0#r_vita_clouds 0#r_zfar 2000#r_zfar 1500#r_zfar 1000#base";
	}
	if ( steps_s == "ascscan" )
	{
		// Ascension's draw load by source (measurement switches) and the candidate levers
		steps_s = "base#r_drawWorld 0#r_drawSModels 0#r_drawXModels 0#r_drawBModels 0#fx_draw 0#fxthin 199#fxthin 1#fxthin 2#r_zfar 3000#r_zfar 2000#r_zfar 1500#r_lodBiasRigid 1000#r_lodBiasRigid 5000#r_lodScaleRigid 32#base";
	}
	if ( steps_s == "lightscan" )
	{
		// lighting investigation (2026-12-09): the world-batching and lightmap switches the renderer reads every frame
		// (r_vita_lmbake and bo1_vita_lmmips are read at the map's start: whole-run levers, not steps)
		steps_s = "base#r_vita_worldsort 0#r_vita_worldsortbig 0#r_vita_worldmergekey 1#r_vita_worldmergekey 0#r_vita_lmprefetch 0#r_vita_fastlmap 1#r_lightMap 2#base";
	}
	if ( steps_s == "lmshots" )
	{
		// a whole-run lightmap lever (r_vita_lmbake 0, bo1_vita_lmmips 1 on the command line): the views twice, plus
		// the half-precision path, which only exists while the lightmaps are not baked
		steps_s = "base#r_vita_fastlmap 1#base";
	}
	if ( steps_s == "hdscan" )
	{
		// HD MODE (+set r_vita_quality 1): each HD feature off in turn
		steps_s = "base#r_vita_shadows 0#r_vita_worldlight 0#r_vita_hdmodels 0#base";
	}
	if ( steps_s == "fx" )
	{
		steps_s = "base#fx_draw 0#fx_vita_cullsize 1#fx_vita_cullsize 0.5#fx_vita_cullsize 0.25#fx_drawClouds 0#fx_mod_offscreenDraw 0#base";
	}
	if ( steps_s == "" )
	{
		steps_s = bench_cull_default_steps();
	}
	views = GetDvarInt( #"bench_cull_views" );
	if ( views < 1 )
	{
		views = 6;
	}
	steps = StrTok( steps_s, "#" );
	level thread bench_cull_keep_clear();
	bench_say( "BENCHMARK CULLING SCAN: " + steps.size + " steps, do not touch the controls" );
	bench_hold( player, 0, t0 );
	flag_clear( "spawn_zombies" );
	bench_kill_zombies();
	// bench_cull_resume: the step to start at. Ascension and Moon fast-restart the level in Vita3K (heap full) every few
	// minutes; each finished step is remembered in this dvar (dvars survive the restart), so the scan goes on where it was.
	first = GetDvarInt( #"bench_cull_resume" );
	if ( first > 0 && first < steps.size )
	{
		bench_log( "cull resume at step " + first );
		// a restart in the middle of a step skips that step's restore: undo it now (bench_cull_undo, saved per step)
		undo = GetDvar( #"bench_cull_undo" );
		if ( undo != "" )
		{
			bench_log( "cull resume undo " + undo );
			SetDvar( "bo1_abtest", "restore;" + undo + "|restore;" + undo );
			bench_hold( player, 0, GetTime() + 3000 );
		}
	}
	else
	{
		first = 0;
	}
	for ( i = first; i < steps.size; i++ )
	{
		if ( steps[i] == "base" )
		{
			cmds = "r_zfar;r_lodScaleRigid;fx_vita_cullsize;fx_vita_density;fx_mod_offscreenDraw;fx_mod_offscreenUpdateMs;fx_mod_loopSkip;fx_cull_elem_draw;fxthin;fxthin_status;base" + i;
			restore = "";
		}
		else
		{
			pairs = StrTok( steps[i], "," );
			cmds = bench_cull_cmds( pairs );
			rp = [];
			for ( j = 0; j < pairs.size; j++ )
			{
				kv = StrTok( pairs[j], " " );
				rp[j] = kv[0] + " " + GetDvar( kv[0] );
			}
			restore = bench_cull_cmds( rp );
		}
		SetDvar( "bench_cull_undo", restore );
		bench_log( "cull step " + i + " " + steps[i] + " fxthin_status " + GetDvar( #"fxthin_status" ) );
		SetDvar( "bo1_abtest", cmds + "|" + cmds );
		bench_hold( player, 0, GetTime() + 6000 );
		for ( v = 0; v < views; v++ )
		{
			yaw = v * 360 / views;
			bench_log( "cull view " + i + " " + v + " " + yaw + " fx " + GetDvar( #"fxthin_status" ) );
			bench_hold( player, yaw, GetTime() + 11000 );
			bench_log( "cull viewend " + i + " " + v );
		}
		if ( restore != "" )
		{
			SetDvar( "bo1_abtest", "restore;" + restore + "|restore;" + restore );
			bench_hold( player, 0, GetTime() + 5000 );
		}
		SetDvar( "bench_cull_resume", i + 1 );
	}
	SetDvar( "bench_cull_resume", 0 );
	SetDvar( "bench_cull_undo", "" );
	SetDvar( "bo1_abtest", "" );
	bench_finish( player );
}


// ---------------------------------------------------------------------------------------------------------------
// HD MODE LIGHTING HARDWARE CHECK (bench_plan lighthw, 2026-12-09; perf/LIGHTING.md). Needs HD MODE: the app's command
// line carries +set r_vita_quality 1 (the BENCH apps start straight into the map, so the menu's HD MODE switch is not
// used). Each HD feature against its own off value with the engine's in-run A/B: idle (GPU-bound, the world's primary
// lights add ~30 % world draws in the Vita3K scan), then the full horde, where the shadow map has casters. About 8 min.
bench_lighthw( player, t0 )
{
	bench_say( "BENCHMARK HD LIGHTING: do not touch the controls (about 8 min)" );
	bench_hold( player, 0, t0 );
	bench_log( "lighthw r_vita_quality " + GetDvar( #"r_vita_quality" ) + " worldlight " + GetDvar( #"r_vita_worldlight" ) + " shadows " + GetDvar( #"r_vita_shadows" ) + " hdmodels " + GetDvar( #"r_vita_hdmodels" ) );

	bench_say( "HD LIGHTING: idle" );
	flag_clear( "spawn_zombies" );
	bench_kill_zombies();
	bench_hold( player, 0, GetTime() + 5000 );
	bench_lever_block( player, "r_vita_worldlight", "1", "0", 60 );
	bench_lever_block( player, "r_vita_shadows", "1", "0", 40 );
	bench_lever_block( player, "r_vita_hdmodels", "1", "0", 40 );

	bench_say( "HD LIGHTING: horde" );
	flag_set( "spawn_zombies" );
	level thread bench_goto_round( 15 );
	t_end = GetTime() + 120000;
	while ( bench_zombie_count() < 22 && GetTime() < t_end )
	{
		bench_hold( player, 0, GetTime() + 1000 );
	}
	bench_hold( player, 0, GetTime() + 10000 );
	bench_lever_block( player, "r_vita_shadows", "1", "0", 60 );
	bench_lever_block( player, "r_vita_worldlight", "1", "0", 60 );

	bench_finish( player );
}


// INVISIBLE OPTIMIZATIONS PACKAGE (bench_plan optall, 2026-12-11): one run that times every runtime lever of the
// "doing less work" brief (INVISIBLE_OPTIMIZATIONS.md) with the engine's in-run A/B. The between-run part (the exact
// server fast paths) is the app's command line: app OPT0 has them off, app OPT1 on. Idle (GPU-bound): mid-scene flush
// 128 / 0, then effects drawn / not drawn (the effects' GPU share; not a setting to keep). Full horde (CPU-bound):
// far-zombie run-animation rate (bo1_mod_ailod 0 / 1), effects drawn / not drawn, effects processed / not
// (fx_enable: the CPU share the effects thinning mods go after). About 8 minutes.
bench_optall( player, t0 )
{
	bench_say( "BENCHMARK OPT: do not touch the controls (about 8 min)" );
	bench_hold( player, 0, t0 );

	bench_say( "OPT: idle" );
	flag_clear( "spawn_zombies" );
	bench_kill_zombies();
	bench_hold( player, 0, GetTime() + 5000 );
	bench_lever_block( player, "r_vita_midflush", "128", "0", 50 );
	bench_lever_block( player, "fx_draw", "1", "0", 40 );

	bench_say( "OPT: horde" );
	flag_set( "spawn_zombies" );
	level thread bench_goto_round( 15 );
	t_end = GetTime() + 120000;
	while ( bench_zombie_count() < 22 && GetTime() < t_end )
	{
		bench_hold( player, 0, GetTime() + 1000 );
	}
	bench_hold( player, 0, GetTime() + 10000 );
	bench_lever_block( player, "bo1_mod_ailod", "0", "1", 60 );
	bench_lever_block( player, "fx_draw", "1", "0", 40 );
	bench_lever_block( player, "fx_enable", "1", "0", 40 );

	bench_finish( player );
}

// CULLING HARDWARE CHECK (bench_plan cullhw, 2026-12-09): the two levers the Vita3K culling scan ranked first, timed on
// the Vita with the engine's in-run A/B (bench_lever_block, the same as bench_plan levers). Spawn view, no zombies:
// render distance <yours> / 1500 and <yours> / 1000 (fewer draws: predicted -1.5 to -2.5 ms in this GPU-bound view),
// then effects drawn / not drawn (fx_draw: the effects' share of the frame; not a setting to keep). Full horde: effects
// drawn / not drawn and processed / not (fx_enable: the effects' CPU share in the CPU-bound horde), then render distance
// <yours> / 1500. About 8 minutes.
bench_cullhw( player, t0 )
{
	bench_say( "BENCHMARK CULLING: do not touch the controls (about 8 min)" );
	bench_hold( player, 0, t0 );
	yours = GetDvar( #"r_zfar" );

	bench_say( "CULLING: idle" );
	flag_clear( "spawn_zombies" );
	bench_kill_zombies();
	bench_hold( player, 0, GetTime() + 5000 );
	bench_lever_block( player, "r_zfar", yours, "1500", 60 );
	bench_lever_block( player, "r_zfar", yours, "1000", 60 );
	bench_lever_block( player, "fx_draw", "1", "0", 40 );

	bench_say( "CULLING: horde" );
	flag_set( "spawn_zombies" );
	level thread bench_goto_round( 15 );
	t_end = GetTime() + 120000;
	while ( bench_zombie_count() < 22 && GetTime() < t_end )
	{
		bench_hold( player, 0, GetTime() + 1000 );
	}
	bench_hold( player, 0, GetTime() + 10000 );
	bench_lever_block( player, "fx_draw", "1", "0", 40 );
	if ( GetDvar( #"bench_cullhw_fxenable" ) != "0" )
	{
		bench_lever_block( player, "fx_enable", "1", "0", 40 );
	}
	bench_lever_block( player, "r_zfar", yours, "1500", 60 );

	bench_finish( player );
}


// ---------------------------------------------------------------------------------------------------------------
// EFFECTS AND SMART DRAW DISTANCE HARDWARE CHECK (bench_plan fxhw, 2026-12-09). Needs the SMART DRAW DISTANCE modifier
// ticked with BENCHMARK: it carries the effects thinning (client script, dvar fxthin: 0 original, 1 moderate,
// 2 aggressive) and writes smartdist_value, the map's render distance. Every block is the engine's in-run A/B
// (bench_lever_block: A and B alternate every 5 s window in the same scene). fxthin_now 1 (preset) makes the thinning
// switch at once (otherwise paused effects let their last particles die out). Spawn view, no zombies: effects
// moderate / aggressive against the original, render distance <yours> / <smart>, then both together. Full horde:
// effects moderate / aggressive and both together. About 10 minutes. Runs on any map (Kino first, Call of the Dead
// optional).
bench_fxhw( player, t0 )
{
	bench_say( "BENCHMARK EFFECTS: do not touch the controls (about 10 min)" );
	bench_hold( player, 0, t0 );
	yours = GetDvar( #"r_zfar" );
	smart = GetDvar( #"smartdist_value" );
	if ( smart == "" || smart == "none" )
	{
		smart = yours;
		bench_log( "fxhw: SMART DRAW DISTANCE not ticked or map not in its table - render distance blocks compare " + yours + " with itself" );
	}
	if ( GetDvar( #"fxthin_status" ) == "" || GetDvar( #"fxthin_status" ) == "none" )
	{
		bench_say( "WARNING: tick SMART DRAW DISTANCE with BENCHMARK - the effects levels are not loaded" );
	}
	bench_log( "fxhw map " + GetDvar( #"mapname" ) + " r_zfar yours " + yours + " smart " + smart + " fx " + GetDvar( #"fxthin_status" ) );

	bench_say( "EFFECTS: idle" );
	flag_clear( "spawn_zombies" );
	bench_kill_zombies();
	bench_hold( player, 0, GetTime() + 5000 );
	bench_lever_block( player, "fxthin", "0", "1", 60 );
	bench_lever_block( player, "fxthin", "0", "2", 60 );
	bench_lever_block( player, "r_zfar", yours, smart, 60 );
	bench_pair_block( player, "fxthin 0,r_zfar " + yours, "fxthin 2,r_zfar " + smart, "fxthin,r_zfar", 60 );

	bench_say( "EFFECTS: horde" );
	flag_set( "spawn_zombies" );
	level thread bench_goto_round( 15 );
	t_end = GetTime() + 120000;
	while ( bench_zombie_count() < 22 && GetTime() < t_end )
	{
		bench_hold( player, 0, GetTime() + 1000 );
	}
	bench_hold( player, 0, GetTime() + 10000 );
	bench_lever_block( player, "fxthin", "0", "1", 60 );
	bench_lever_block( player, "fxthin", "0", "2", 60 );
	bench_pair_block( player, "fxthin 0,r_zfar " + yours, "fxthin 2,r_zfar " + smart, "fxthin,r_zfar", 60 );

	bench_finish( player );
}


// two settings at once: a / b are "dvar value,dvar value", echo "dvar,dvar" (values in force printed each window)
bench_pair_block( player, a, b, echo, secs )
{
	ca = bench_cull_cmds( StrTok( a, "," ) );
	cb = bench_cull_cmds( StrTok( b, "," ) );
	SetDvar( "bo1_abtest", ca + "|" + cb );
	bench_hold( player, 0, GetTime() + secs * 1000 );
	SetDvar( "bo1_abtest", "" );
	SetDvar( "bo1_abtest", ca + "|" + ca );
	bench_hold( player, 0, GetTime() + 5000 );
	SetDvar( "bo1_abtest", "" );
}


// ---------------------------------------------------------------------------------------------------------------
// FIXED-CAMERA LIGHTING VIEWS (bench_plan lshots, 2026-12-10; perf/BAKED_LIGHT.md): the same camera positions every
// run, so pictures of default mode, HD MODE and the baked lightmaps can be compared pixel for pixel. The cameras are the
// map's player respawn points (one or more in every zone), looked at along the four compass headings (0, 90, 180, 270).
// Every view is held lshot_hold seconds (default 6); "lshot <point> <way> ..." goes to games_mp.log (padded so the
// buffered log is written out). lshot_first / lshot_last (dvars) pick a range of points.
bench_flush()
{
	for ( k = 0; k < 4; k++ )
	{
		for ( i = 0; i < 25; i++ )
		{
			bench_log( "pad" );
		}
		wait( 0.05 );
	}
}


// view marker: four 20 px squares in the top-left corner, the view number in base 4 (black, red, green, blue), so a
// screenshot says which view it shows whatever the timing
bench_lshot_marker( player )
{
	level.lshot_marks = [];
	for ( i = 0; i < 4; i++ )
	{
		h = NewClientHudElem( player );
		h.horzAlign = "left";
		h.vertAlign = "top";
		h.alignX = "left";
		h.alignY = "top";
		h.x = i * 20;
		h.y = 0;
		h.foreground = true;
		h.sort = 1000;
		h.alpha = 1;
		h SetShader( "white", 20, 20 );
		h.color = ( 0, 0, 0 );
		level.lshot_marks[i] = h;
	}
}


bench_lshot_mark( n )
{
	for ( i = 0; i < 4; i++ )
	{
		dgt = n - 4 * int( n / 4 );
		n = int( n / 4 );
		c = ( 0, 0, 0 );
		if ( dgt == 1 )
		{
			c = ( 1, 0, 0 );
		}
		if ( dgt == 2 )
		{
			c = ( 0, 1, 0 );
		}
		if ( dgt == 3 )
		{
			c = ( 0, 0, 1 );
		}
		level.lshot_marks[i].color = c;
	}
}


bench_lshots( player, t0 )
{
	bench_hold( player, 0, t0 );
	flag_clear( "spawn_zombies" );
	bench_kill_zombies();
	bench_lshot_marker( player );
	pts = GetStructArray( "player_respawn_point", "targetname" );
	hold = GetDvarInt( #"lshot_hold" );
	if ( hold < 1 )
	{
		hold = 6;
	}
	first = GetDvarInt( #"lshot_first" );
	last = GetDvarInt( #"lshot_last" );
	if ( last < 1 || last > pts.size )
	{
		last = pts.size;
	}
	bench_log( "lshots points " + pts.size + " range " + first + " " + last + " hold " + hold );
	for ( p = first; p < last; p++ )
	{
		for ( d = 0; d < 4; d++ )
		{
			pt = pts[p];
			view = p * 4 + d;
			level.bench_origin = pt.origin;
			level.bench_angles = ( 0, d * 90, 0 );
			player SetOrigin( pt.origin );
			player SetPlayerAngles( level.bench_angles );
			bench_lshot_mark( view + 1 );
			bench_log( "lshot " + view + " point " + p + " way " + d + " origin " + pt.origin + " angles " + level.bench_angles + " zone " + pt.script_noteworthy );
			bench_hold( player, 0, GetTime() + hold * 1000 );
		}
	}
	SetDvar( "bo1_abtest", "" );
	bench_finish( player );
}
