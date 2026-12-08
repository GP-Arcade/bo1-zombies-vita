// ZOMBIE HITS MOD - not part of the original game. How many hits from ordinary zombies a player takes before going
// down. Shipped by each preset modifier (mods/zombiehits2 ... mods/zombiehits5); every preset carries an identical
// copy of this file at maps/zombiehits/_zombiehits.gsc, because only the selected modifiers are on the search path.
// Each preset's maps/<preset>/_hooks.gsc calls start( <hits> ) from the shared "_zombiemode_ffotd::main_end" hook.
//
// How: the retail damage callback (maps\_callbackglobal Callback_PlayerDamage) asks level.overridePlayerDamage
// (retail maps\_zombiemode player_damage_override) how much damage to apply, and the engine's finishPlayerDamage then
// takes it off the player's health and starts Last Stand at 0 health BEFORE the "damage" notify is sent
// (bo1-zombies-decompiled src/game_mp/g_client_script_cmd_mp.cpp, SP branch of finishPlayerDamage). So a script waiting
// on "damage" is too late to stop a downing hit, and this wraps level.overridePlayerDamage instead:
//   - only an ordinary zombie's melee hit is counted: an AI attacker with animname "zombie" and means of death
//     "MOD_MELEE" (actor melee is MOD_MELEE, 7, or MOD_BAYONET, src/game/g_weapon.cpp Melee_DoDamage). Dogs
//     ("zombie_dog"), napalm, sonic, thief, monkeys, astronauts, the director, fire, explosions, falls, Gersch and
//     everything else go to the retail function untouched.
//   - below the limit the hit still lands (red screen, sound, health drop) but never takes the last point of health.
//   - the hit that reaches the limit is made lethal (health 1 before the retail function runs), so retail decides the
//     rest exactly as for any downing hit: Last Stand, solo Quick Revive, co-op revive, game over.
//   - the count goes back to 0 once the player's health has regenerated to full, and after Last Stand ends (revive,
//     solo self-revive, respawn). So N means N hits before the player gets a chance to recover, as in the retail game.
//   - Juggernog adds vita_zombie_hits_jugg hits (default 2: retail 100 health / 50 per hit is 2 hits, Juggernog's 160
//     is 4).
// Dvars (all optional): vita_zombie_hits (a number > 0 wins over the preset), vita_zombie_hits_jugg (extra hits with
// Juggernog), vita_zombie_hits_log 1 (one log line per counted hit).
// If level.overridePlayerDamage is not set when the map starts, nothing is changed and the game stays retail.

#include maps\_utility;
#include common_scripts\utility;


start( preset )
{
	// two presets ticked at once: the highest one wins (every hook runs in this frame, before the wait below)
	if ( !IsDefined( level.zhits_preset ) || preset > level.zhits_preset )
	{
		level.zhits_preset = preset;
	}
	if ( IsDefined( level.zhits_started ) )
	{
		return;
	}
	level.zhits_started = true;

	// let every selected preset's hook run and maps\_zombiemode::main() finish first
	waittillframeend;

	hits = GetDvarInt( #"vita_zombie_hits" );
	if ( hits <= 0 )
	{
		hits = level.zhits_preset;
	}
	if ( hits < 1 )
	{
		hits = 1;
	}
	level.zhits_hits = hits;

	level.zhits_jugg_extra = 2;
	if ( GetDvar( #"vita_zombie_hits_jugg" ) != "" )
	{
		level.zhits_jugg_extra = GetDvarInt( #"vita_zombie_hits_jugg" );
	}
	if ( level.zhits_jugg_extra < 0 )
	{
		level.zhits_jugg_extra = 0;
	}

	if ( !IsDefined( level.overridePlayerDamage ) )
	{
		LogPrint( "zombiehits: level.overridePlayerDamage is not set: zombie hits stay retail\n" );
		return;
	}
	level.zhits_retail_damage = level.overridePlayerDamage;
	level.overridePlayerDamage = ::player_damage;
	LogPrint( "zombiehits: on, " + level.zhits_hits + " hits, +" + level.zhits_jugg_extra + " with Juggernog\n" );

	players = get_players();
	for ( i = 0; i < players.size; i++ )
	{
		players[i] thread player_watch();
	}
	level thread on_player_connect();
}


on_player_connect()
{
	for ( ;; )
	{
		level waittill( "connecting", player );
		player thread player_watch();
	}
}


// the count goes back to 0 at full health and when Last Stand ends
player_watch()
{
	self endon( "disconnect" );
	if ( IsDefined( self.zhits_watched ) )
	{
		return;
	}
	self.zhits_watched = true;
	self.zhits_count = 0;
	for ( ;; )
	{
		wait( 0.1 );
		if ( self maps\_laststand::player_is_in_laststand() )
		{
			self.zhits_count = 0;
			while ( self maps\_laststand::player_is_in_laststand() )
			{
				wait( 0.1 );
			}
			self.zhits_count = 0;
			continue;
		}
		if ( self.zhits_count > 0 && IsDefined( self.maxhealth ) && self.health >= self.maxhealth )
		{
			self.zhits_count = 0;
		}
	}
}


is_zombie_hit( attacker, mod )
{
	if ( !IsDefined( attacker ) || !IsDefined( mod ) || !IsAI( attacker ) )
	{
		return false;
	}
	if ( !IsDefined( attacker.animname ) || attacker.animname != "zombie" )
	{
		return false;
	}
	return mod == "MOD_MELEE";
}


hit_limit()
{
	limit = level.zhits_hits;
	if ( self HasPerk( "specialty_armorvest" ) )
	{
		limit += level.zhits_jugg_extra;
	}
	return limit;
}


// level.overridePlayerDamage: returns the damage the engine takes off self.health
player_damage( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, modelIndex, psOffsetTime )
{
	retail = level.zhits_retail_damage;
	if ( !is_zombie_hit( eAttacker, sMeansOfDeath ) || self maps\_laststand::player_is_in_laststand() )
	{
		return self [[ retail ]]( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, modelIndex, psOffsetTime );
	}

	// one swing that touches twice counts once (retail ignores the same attacker for 0.1 s and returns 0)
	now = GetTime();
	if ( IsDefined( self.zhits_last_attacker ) && self.zhits_last_attacker == eAttacker && now - self.zhits_last_time < 100 )
	{
		return 0;
	}
	self.zhits_last_attacker = eAttacker;
	self.zhits_last_time = now;

	if ( !IsDefined( self.zhits_count ) )
	{
		self.zhits_count = 0;
	}
	self.zhits_count++;
	limit = self hit_limit();

	if ( self.zhits_count >= limit )
	{
		// the downing hit: retail must see it as lethal so its own Last Stand / Quick Revive / game over rules run
		zhits_log( "hit " + self.zhits_count + "/" + limit + ": down (health " + self.health + ")" );
		self.zhits_count = 0;
		if ( self.health > 1 )
		{
			self.health = 1;
		}
		return self [[ retail ]]( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, modelIndex, psOffsetTime );
	}

	// not the last hit: the player stays up. Retail's damage for an ordinary zombie is the attacker's meleeDamage, else
	// 50; only when that would not down the player is retail asked (it then takes its non-lethal path: sound, rumble).
	expected = 50;
	if ( IsDefined( eAttacker.meleeDamage ) )
	{
		expected = eAttacker.meleeDamage;
	}
	zhits_log( "hit " + self.zhits_count + "/" + limit + " (health " + self.health + ")" );
	if ( expected < self.health )
	{
		damage = self [[ retail ]]( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, modelIndex, psOffsetTime );
		if ( IsDefined( damage ) && damage >= self.health )
		{
			damage = self.health - 1;
		}
		return damage;
	}
	eAttacker notify( "hit_player" );
	if ( self.health > 1 )
	{
		return self.health - 1;
	}
	return 0;
}


zhits_log( msg )
{
	if ( GetDvarInt( #"vita_zombie_hits_log" ) != 0 )
	{
		LogPrint( "zombiehits: " + msg + "\n" );
	}
}
