// FREE ROAM - not part of the original game.
// A map with no zombies and no rounds, for walking around and looking at it (made to compare a map's original
// lighting with a re-baked one, side by side in two Vita3K windows or on the Vita).
//
// What it does, on every map that runs the shared _zombiemode_ffotd hook:
//   - zombie spawning off: clears the retail flag "spawn_zombies", which retail round_spawning() waits on before
//     every spawn (the same switch the sandbox mod's spawning pad and the BENCHMARK mod use). Round 1 then never ends,
//     so no dog, monkey or thief round comes either. A watcher clears the flag again if another script sets it.
//   - anything that spawns anyway (a map's own special enemy, Moon's No Man's Land, a boss) is killed within half a
//     second, as the sandbox and BENCHMARK mods kill zombies (DoDamage health + 666). Scripted enemies marked
//     ignore_devgui_death (retail's own "do not kill from the dev menu" mark) are left alone; zombies also ignore you
//     (player.ignoreme), so one that is left alone does not come for you.
//   - points: froam_points added to each player at the start (and to a player who joins later), as the sandbox mod
//     does (maps\_zombiemode_score::add_to_player_score). 500,000 opens every door and pays for perks and the box.
//   - god mode (froam_god 1): EnableInvulnerability, health kept full, and the out-of-playable-area check (Ascension
//     and later maps kill a player outside every zone volume) switched off the way the BENCHMARK mod does it.
//   - froam_open_doors 1: every door, airlock and debris pile opened for free at the start, as the sandbox mod's
//     open-sesame does (each buy trigger notified while dvar zombie_unlock_all is 1).
//   - froam_zombies 1: zombies on (for testing a built map's zombie paths and spawners): spawning stays on, nothing is
//     removed and zombies come for you; god mode, points, doors and power work as above. Rounds then run as usual.
//   - froam_power 1: uses the power switch's trigger once (targetname use_elec_switch, as the sandbox mod does on Five,
//     or use_power_switch), if the map has one under one of those names. Otherwise nothing happens; turn it on by hand.
//
// Settings are dvars, set on the args line of vita_mod.txt (a dvar left out falls back to the default below).

#include maps\_utility;
#include common_scripts\utility;
#include maps\_zombiemode_utility;

start()
{
	if ( IsDefined( level.froam_started ) )
	{
		return;
	}
	level.froam_started = true;

	level.froam_points = froam_setting( "froam_points", 500000 );
	level.froam_open_doors = froam_setting( "froam_open_doors", 0 );
	level.froam_power = froam_setting( "froam_power", 0 );
	level.froam_god = froam_setting( "froam_god", 1 );
	level.froam_zombies = froam_setting( "froam_zombies", 0 );

	if ( level.froam_god )
	{
		// read by retail player_out_of_playable_area_monitor() before it kills a player
		level.player_out_of_playable_area_monitor_callback = ::froam_never_out_of_area;
		// every hit on a player passes here from the first frame (EnableInvulnerability comes 1 s after the players
		// spawn): god mode takes it out, and the screen says what it was, so a built map's bad spot shows itself
		level.froam_retail_damage = level.overridePlayerDamage;
		level.overridePlayerDamage = ::froam_player_damage;
	}

	if ( !level.froam_zombies )
	{
		level thread froam_spawning_off();
	}
	level thread froam_main();
}


froam_setting( name, fallback )
{
	if ( GetDvar( name ) == "" )
	{
		return fallback;
	}
	return GetDvarInt( name );
}


froam_log( msg )
{
	LogPrint( "freeroam: " + msg + "\n" );
}


froam_never_out_of_area()
{
	return false;
}


froam_player_damage( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, modelIndex, psOffsetTime )
{
	if ( level.froam_god )
	{
		now = GetTime();
		if ( !IsDefined( self.froam_said ) || now - self.froam_said > 1000 )
		{
			self.froam_said = now;
			from = "the world";
			if ( IsDefined( eAttacker ) && IsDefined( eAttacker.classname ) )
			{
				from = eAttacker.classname;
			}
			how = "?";
			if ( IsDefined( sMeansOfDeath ) )
			{
				how = sMeansOfDeath;
			}
			msg = "god mode stopped " + iDamage + " damage (" + how + ", from " + from + ") at " + self.origin;
			IPrintLnBold( "FREE ROAM: " + msg );
			froam_log( msg );
		}
		return 0;
	}
	if ( IsDefined( level.froam_retail_damage ) )
	{
		return self [[ level.froam_retail_damage ]]( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, modelIndex, psOffsetTime );
	}
	return iDamage;
}


// keeps the retail spawning flag off for the whole game
froam_spawning_off()
{
	while ( !IsDefined( level.flag ) || !IsDefined( level.flag["spawn_zombies"] ) )
	{
		wait( 0.05 );
	}
	flag_clear( "spawn_zombies" );
	froam_log( "spawning off" );
	for ( ;; )
	{
		wait( 0.5 );
		if ( flag( "spawn_zombies" ) )
		{
			flag_clear( "spawn_zombies" );
			froam_log( "spawning was switched on again, switched off" );
		}
	}
}


froam_main()
{
	flag_wait( "all_players_connected" );
	flag_wait( "all_players_spawned" );
	wait( 1 );

	map = Tolower( GetDvar( #"mapname" ) );
	players = get_players();
	froam_log( "on " + map + ", players " + players.size + ", points " + level.froam_points + ", open doors " + level.froam_open_doors + ", power " + level.froam_power + ", god " + level.froam_god + ", zombies " + level.froam_zombies );

	for ( i = 0; i < players.size; i++ )
	{
		players[i] froam_setup_player( true );
	}
	if ( IsDefined( players[0] ) )
	{
		IPrintLnBold( "FREE ROAM: you are at " + players[0].origin );
		froam_log( "player 0 at " + players[0].origin );
	}
	level thread froam_late_players();
	if ( !level.froam_zombies )
	{
		level thread froam_enemy_sweep();
	}
	else
	{
		level thread froam_zombie_log();
	}

	if ( level.froam_power )
	{
		froam_power_on( players[0] );
	}
	if ( level.froam_open_doors )
	{
		froam_open_doors( players[0] );
	}
}


froam_late_players()
{
	for ( ;; )
	{
		level waittill( "connected", player );
		player thread froam_late_player();
	}
}


froam_late_player()
{
	self endon( "disconnect" );
	self waittill( "spawned_player" );
	wait( 0.5 );
	self froam_setup_player( true );
}


froam_setup_player( give_points )
{
	if ( give_points && level.froam_points > 0 )
	{
		self maps\_zombiemode_score::add_to_player_score( level.froam_points );
	}
	self.ignoreme = !level.froam_zombies;
	if ( level.froam_god )
	{
		self EnableInvulnerability();
		self notify( "stop_player_out_of_playable_area_monitor" );
		self thread froam_keep_alive();
	}
	self thread froam_respawn_watch();
}


// a co-op respawn gives a fresh player entity state: set it up again (no new points)
froam_respawn_watch()
{
	self endon( "disconnect" );
	self notify( "froam_respawn_watch" );
	self endon( "froam_respawn_watch" );
	self waittill( "spawned_player" );
	wait( 0.5 );
	self froam_setup_player( false );
}


froam_keep_alive()
{
	self endon( "disconnect" );
	self notify( "froam_keep_alive" );
	self endon( "froam_keep_alive" );
	for ( ;; )
	{
		wait( 0.25 );
		if ( IsAlive( self ) && self.health < self.maxhealth )
		{
			self.health = self.maxhealth;
		}
	}
}


froam_enemy_sweep()
{
	killed = 0;
	for ( ;; )
	{
		enemies = GetAiSpeciesArray( "axis", "all" );
		if ( IsDefined( enemies ) )
		{
			for ( i = 0; i < enemies.size; i++ )
			{
				if ( !IsDefined( enemies[i] ) || !IsAlive( enemies[i] ) || is_true( enemies[i].ignore_devgui_death ) )
				{
					continue;
				}
				enemies[i] DoDamage( enemies[i].health + 666, enemies[i].origin );
				killed++;
				if ( killed <= 20 || killed % 50 == 0 )
				{
					froam_log( "removed an enemy (" + killed + " so far)" );
				}
			}
		}
		wait( 0.5 );
	}
}


// as the sandbox mod's sandbox_power_on(), with a second trigger name for maps that use it
froam_power_on( player )
{
	if ( IsDefined( level.flag ) && IsDefined( level.flag["power_on"] ) && flag( "power_on" ) )
	{
		froam_log( "power already on" );
		return;
	}
	names = array( "use_elec_switch", "use_power_switch" );
	for ( k = 0; k < names.size; k++ )
	{
		trig = GetEnt( names[k], "targetname" );
		if ( IsDefined( trig ) )
		{
			trig notify( "trigger", player );
			froam_log( "power switch used (" + names[k] + ")" );
			wait( 2 );
			return;
		}
	}
	froam_log( "no power switch found by name, turn it on by hand" );
}


// as the sandbox mod's sandbox_open_sesame()
froam_open_doors( player )
{
	SetDvar( "zombie_unlock_all", 1 );
	names = array( "zombie_door", "zombie_airlock_buy", "zombie_debris" );
	n = 0;
	for ( k = 0; k < names.size; k++ )
	{
		ents = GetEntArray( names[k], "targetname" );
		for ( i = 0; i < ents.size; i++ )
		{
			ents[i] notify( "trigger", player );
			n++;
			wait( .05 );
		}
	}
	wait( 1 );
	SetDvar( "zombie_unlock_all", 0 );
	froam_log( "opened " + n + " doors, airlocks and debris piles" );
}


// froam_zombies 1: every 5 s, how many zombies are alive and the nearest one's distance to the first player (in the log)
froam_zombie_log()
{
	last = "";
	for ( ;; )
	{
		wait( 5 );
		enemies = GetAiSpeciesArray( "axis", "all" );
		players = get_players();
		n = 0;
		best = -1;
		if ( IsDefined( enemies ) )
		{
			for ( i = 0; i < enemies.size; i++ )
			{
				if ( !IsDefined( enemies[i] ) || !IsAlive( enemies[i] ) )
				{
					continue;
				}
				n++;
				if ( players.size > 0 )
				{
					d = Int( Distance( enemies[i].origin, players[0].origin ) );
					if ( best < 0 || d < best )
					{
						best = d;
					}
				}
			}
		}
		msg = "zombies alive " + n + ", nearest " + best + " units, round " + level.round_number;
		if ( msg != last )
		{
			froam_log( msg );
			last = msg;
		}
	}
}
