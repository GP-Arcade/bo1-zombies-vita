// DOUBLE TAP 2.0 MOD - not part of the original game. Makes Double Tap Root Beer (Black Ops 1: fire rate +33%) work
// like Double Tap Root Beer 2.0 of the later games (Black Ops 2 onwards: the same faster fire rate, and every shot fires
// a second bullet for no extra ammo, so each bullet weapon does twice the damage).
//
// How: the fire rate part is already the engine's: specialty_rof is the perk Double Tap gives (retail
// maps\_zombiemode_perks), and the engine fires faster for a player who has it. The second bullet is done in script:
// every hit on an AI goes through retail maps\_callbackglobal Callback_ActorDamage, which asks level.overrideActorDamage
// (retail maps\_zombiemode actor_damage_override) how much damage to apply. This wraps it: when the attacker is a player
// with specialty_rof and the hit is a bullet (MOD_RIFLE_BULLET or MOD_PISTOL_BULLET, the two kinds retail
// maps\_zombiemode_spawner treats as gunfire; shotgun pellets are MOD_RIFLE_BULLET too), the damage is multiplied by
// vita_doubletap2_mult (default 2) after the retail function has applied its own rules (Insta-Kill, Headshots Only,
// the water rule on Call of the Dead ...). Headshot and limb multipliers are the engine's and happen before, so they
// stay as they are, and a second bullet lands on the same spot, as in the later games.
//   - unchanged: explosives, grenades, the Ray Gun and other projectiles, wonder weapons (Wunderwaffe, Thundergun,
//     Winter's Howl, Scavenger, Sliquifier ...), fire, the knife and Bowie / Sickle, traps, turrets. Players without
//     Double Tap. Damage to players.
//   - points: retail gives points per hit, not per damage, so a hit still gives the same points; as the zombie dies in
//     fewer hits, a kill gives slightly fewer hit points than with the original perk (the kill bonus is unchanged).
// Dvars (optional): vita_doubletap2_mult (damage factor for bullets with Double Tap, default 2; 1 = retail),
// vita_doubletap2_log 1 (one games_mp.log line per changed hit).
// If level.overrideActorDamage is not set when the map starts, nothing is changed and the game stays retail.

start()
{
	if ( IsDefined( level.dt2_started ) )
	{
		return;
	}
	level.dt2_started = true;

	// let every selected modifier's hook run and maps\_zombiemode::main() finish first
	waittillframeend;

	level.dt2_mult = 2.0;
	if ( GetDvar( #"vita_doubletap2_mult" ) != "" )
	{
		level.dt2_mult = GetDvarFloat( #"vita_doubletap2_mult" );
	}
	level.dt2_log = GetDvarInt( #"vita_doubletap2_log" ) > 0;

	if ( !IsDefined( level.overrideActorDamage ) )
	{
		LogPrint( "doubletap2: level.overrideActorDamage is not set: nothing changed\n" );
		return;
	}
	level.dt2_retail_damage = level.overrideActorDamage;
	level.overrideActorDamage = ::actor_damage;
	LogPrint( "doubletap2: on, bullet damage x" + level.dt2_mult + " with Double Tap\n" );
}


// level.overrideActorDamage: self is the AI that was hit. Must return the damage to apply.
actor_damage( inflictor, attacker, damage, flags, meansofdeath, weapon, vpoint, vdir, sHitLoc, modelIndex, psOffsetTime )
{
	final_damage = self [[ level.dt2_retail_damage ]]( inflictor, attacker, damage, flags, meansofdeath, weapon, vpoint, vdir, sHitLoc, modelIndex, psOffsetTime );

	if ( !IsDefined( final_damage ) || final_damage <= 0 || !IsDefined( attacker ) || !IsPlayer( attacker ) )
	{
		return final_damage;
	}
	if ( !IsDefined( meansofdeath ) || ( meansofdeath != "MOD_RIFLE_BULLET" && meansofdeath != "MOD_PISTOL_BULLET" ) )
	{
		return final_damage;
	}
	if ( !attacker HasPerk( "specialty_rof" ) )
	{
		return final_damage;
	}

	new_damage = int( final_damage * level.dt2_mult );
	if ( level.dt2_log )
	{
		hp = "?";
		if ( IsDefined( self.health ) )
		{
			hp = self.health;
		}
		where = "?";
		if ( IsDefined( sHitLoc ) )
		{
			where = sHitLoc;
		}
		LogPrint( "doubletap2: " + weapon + " " + meansofdeath + " " + where + " " + final_damage + " -> " + new_damage + " (target health " + hp + ")\n" );
	}
	return new_damage;
}
