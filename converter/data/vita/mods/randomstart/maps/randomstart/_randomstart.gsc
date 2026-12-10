// RANDOM START GUN - not part of the original game.
// Each time a player spawns (the start of the game, and a co-op respawn after bleeding out) the starting M1911 is swapped
// for a random gun from the map's mystery box pool, with full ammo. The pool is the box's own list
// (level.zombie_weapons entries with is_in_box: the map's guns plus any a mod such as NUKETOWN GUNS adds), without:
// - wonder weapons and other limited weapons (Ray Gun, Thundergun, Wunderwaffe, Paralyzer, Zap Guns ...: level.limited_weapons) and toggles,
// - grenades and other offhand items (Cymbal Monkey, Matryoshka dolls, Gersch device ...),
// - Pack-a-Punched guns (the box never holds them) and guns the player already has.
// Last stand keeps the game's rule: a pistol you carry is used, otherwise you get the M1911 while down.

#include maps\_utility;
#include common_scripts\utility;
#include maps\_zombiemode_utility;

main_end()
{
	level thread on_connect();
}

on_connect()
{
	for ( ;; )
	{
		level waittill( "connecting", player );
		player thread on_spawn();
	}
}

on_spawn()
{
	self endon( "disconnect" );
	for ( ;; )
	{
		self waittill( "spawned_player" );
		self thread swap_start_pistol();
	}
}

swap_start_pistol()
{
	self endon( "disconnect" );
	self endon( "death" );
	// the loadout (knife + M1911) is given in the spawn callback; wait for it, at most 3 s
	for ( i = 0; i < 60 && !self HasWeapon( "m1911_zm" ); i++ )
	{
		wait 0.05;
	}
	if ( !self HasWeapon( "m1911_zm" ) )
	{
		return;
	}
	flag_wait( "all_players_connected" );
	gun = pick_gun( self );
	if ( !IsDefined( gun ) )
	{
		return;
	}
	self TakeWeapon( "m1911_zm" );
	self GiveWeapon( gun );
	self GiveMaxAmmo( gun );
	self SwitchToWeapon( gun );
	LogPrint( "RANDOM START GUN: " + self.playername + " starts with " + gun + "\n" );
	// the level load can hand out the loadout a second time (_zombiemode_load / _loadout give_loadout): for the next
	// 10 s an M1911 that comes back while the player still has the start gun (and is not down) is taken again
	for ( i = 0; i < 100; i++ )
	{
		wait 0.1;
		if ( !self HasWeapon( gun ) || self maps\_laststand::player_is_in_laststand() )
		{
			return;
		}
		if ( self HasWeapon( "m1911_zm" ) )
		{
			self TakeWeapon( "m1911_zm" );
			self SwitchToWeapon( gun );
		}
	}
}

pick_gun( player )
{
	if ( !IsDefined( level.zombie_weapons ) )
	{
		return undefined;
	}
	keys = GetArrayKeys( level.zombie_weapons );
	pool = [];
	for ( i = 0; i < keys.size; i++ )
	{
		w = keys[i];
		if ( !maps\_zombiemode_weapons::get_is_in_box( w ) )
		{
			continue;
		}
		if ( is_wonder_weapon( w ) || ( IsDefined( level.limited_weapons ) && IsDefined( level.limited_weapons[w] ) ) )
		{
			continue;
		}
		if ( IsDefined( level.zombie_weapon_toggles ) && IsDefined( level.zombie_weapon_toggles[w] ) )
		{
			continue;
		}
		if ( WeaponType( w ) == "grenade" || WeaponInventoryType( w ) != "primary" )
		{
			continue;
		}
		if ( IsSubStr( w, "_upgraded" ) || player HasWeapon( w ) )
		{
			continue;
		}
		pool[pool.size] = w;
	}
	if ( !pool.size )
	{
		return undefined;
	}
	return pool[RandomInt( pool.size )];
}

// the wonder weapons of the original maps and of NUKETOWN GUNS, by name (most are limited weapons too; the Ray Gun is not)
is_wonder_weapon( w )
{
	switch ( w )
	{
	case "ray_gun_zm":
	case "thundergun_zm":
	case "tesla_gun_zm":
	case "freezegun_zm":
	case "sniper_explosive_zm":
	case "humangun_zm":
	case "shrink_ray_zm":
	case "microwavegun_zm":
	case "microwavegundw_zm":
	case "slowgun_zm":
		return true;
	}
	return false;
}
