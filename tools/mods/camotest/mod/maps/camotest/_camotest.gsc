// CAMO TEST - not part of the original game. A test of a texture mod: an original camo pattern on the guns.
//
// The picture: the mod folder holds camotest_images.iwd with images/camo_packapunch_c.iwi, an original pattern (teal,
// mint, orange and charcoal shards; drawn by tools/mods/camotest/build.py, nothing from the game). That is the name of
// the game's Pack-a-Punch camo picture, which the zombies zones already hold as an image asset, so only the pixels have
// to come from somewhere else: a ticked modifier's folder is on the search path above main/, so this file stands in for
// the game's. Every Pack-a-Punched gun shows the new pattern. (A camo on an ordinary gun is another matter: camo 15
// shows nothing there, and the other camo slots have no pictures in the Vita data - tools/mods/camos, PR #15.)
//
// This script only makes the check quick: a few seconds into the game it gives each player one Pack-a-Punched gun
// (the first of CAMO_GUNS the map has), the same way the Pack-a-Punch machine does, says so on screen and in the log.
//
// What to look for: the message "CAMO TEST: Pack-a-Punched <gun>" and teal and orange shards on that gun. The usual
// Pack-a-Punch camo instead means the picture did not load (see the README for the fallback). No message at all means
// this script did not run.
// Log: games_mp.log lines "camotest: ...".

#include maps\_utility;
#include common_scripts\utility;


// ====================================================================================================================
// SETTINGS - change these, then copy the file to the Vita again.
// ====================================================================================================================
settings()
{
	// true: each player gets one Pack-a-Punched gun at the start. false: nothing is given (Pack-a-Punch a gun yourself).
	level.camotest_give_gun = true;

	// The guns to try, in order: the first one the map has gets Pack-a-Punched and given.
	level.camotest_guns = array( "m14_zm", "mp5k_zm", "ak74u_zm", "m16_zm", "mp40_zm", "thompson_zm", "kar98k_zm",
		"m1carbine_zm" );

	// Maps without a Pack-a-Punch machine: nothing is given there.
	level.camotest_skip_maps = array( "zombie_cod5_prototype" );
}
// ====================================================================================================================


start()
{
	if ( IsDefined( level.camotest_started ) )
	{
		return;
	}
	level.camotest_started = true;
	settings();

	// let maps\_zombiemode::main() and the map's own scripts finish setting up first
	waittillframeend;
	flag_wait( "all_players_connected" );

	mapname = GetDvar( #"mapname" );
	gun = camotest_pick_gun( mapname );
	LogPrint( "camotest: on, map " + mapname + ", test gun " + gun + "\n" );

	players = get_players();
	for ( i = 0; i < players.size; i++ )
	{
		players[i] thread camotest_player( gun );
	}
}


// the first gun of the list (else any gun) that this map has with a Pack-a-Punch version; "none" when there is none
camotest_pick_gun( mapname )
{
	if ( !level.camotest_give_gun || !IsDefined( level.zombie_weapons ) )
	{
		return "none";
	}
	for ( i = 0; i < level.camotest_skip_maps.size; i++ )
	{
		if ( mapname == level.camotest_skip_maps[i] )
		{
			return "none";
		}
	}
	for ( i = 0; i < level.camotest_guns.size; i++ )
	{
		if ( camotest_has_upgrade( level.camotest_guns[i] ) )
		{
			return level.camotest_guns[i];
		}
	}
	keys = GetArrayKeys( level.zombie_weapons );
	for ( i = 0; i < keys.size; i++ )
	{
		if ( camotest_has_upgrade( keys[i] ) && !IsSubStr( keys[i], "dw_" ) && !IsSubStr( keys[i], "minigun" ) )
		{
			return keys[i];
		}
	}
	return "none";
}


camotest_has_upgrade( weapon )
{
	if ( !IsDefined( level.zombie_weapons[weapon] ) )
	{
		return false;
	}
	return IsDefined( level.zombie_weapons[weapon].upgrade_name );
}


camotest_player( gun )
{
	self endon( "disconnect" );

	// once the player holds a gun (spawned, HUD up), at most 20 s
	for ( t = 0; t < 40 && self GetCurrentWeapon() == "none"; t++ )
	{
		wait 0.5;
	}
	wait 2;

	if ( gun == "none" )
	{
		self IPrintLnBold( "CAMO TEST is on: Pack-a-Punch a gun to see the camo" );
		LogPrint( "camotest: player " + self GetEntityNumber() + ": no test gun on this map\n" );
		return;
	}

	upgrade = level.zombie_weapons[gun].upgrade_name;
	if ( !self HasWeapon( upgrade ) )
	{
		// as the Pack-a-Punch machine gives it (maps\sandbox\_sandbox.gsc pad_pack_current_weapon does the same)
		self GiveWeapon( upgrade, 0, self maps\_zombiemode_weapons::get_pack_a_punch_weapon_options( upgrade ) );
		self GiveStartAmmo( upgrade );
	}
	self SwitchToWeapon( upgrade );

	self IPrintLnBold( "CAMO TEST: Pack-a-Punched " + gun + " - look for teal and orange shards" );
	LogPrint( "camotest: player " + self GetEntityNumber() + " given " + upgrade + " (from " + gun + "), holding "
		+ self GetCurrentWeapon() + "\n" );
}
