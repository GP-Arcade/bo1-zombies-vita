// HARMLESS MOD - not part of the original game. Makes the two boss-like zombies harmless and indifferent to gunfire:
//   "romero": George A. Romero on Call of the Dead (animname "director_zombie", retail maps\_zombiemode_ai_director.gsc)
//   "astro":  the astronaut zombie on Moon (animname "astro_zombie", retail maps\_zombiemode_ai_astro.gsc)
// Shipped by mods/harmlessromero and mods/harmlessastro; each carries an identical copy of this file at
// maps/harmless/_harmless.gsc, because only the selected modifiers are on the search path. Each one's
// maps/<mod>/_hooks.gsc calls start( "romero" ) / start( "astro" ) from the shared "_zombiemode_ffotd::main_end" hook.
//
// Nothing here names a function of those retail files: they are only in Call of the Dead's / Moon's zones, and a
// reference would not link on the other maps. Everything is done through the fields the retail scripts read.
//
// How, Romero (retail behaviour in brackets):
//   - he never gets angry. [Damage from a player (actor_full_damage_func), from anything else (non_attacker_func), the
//     Wunderwaffe (tesla_damage_func) and his own hit on a player (player_damage_override's notify "hit_player") all
//     wake him: "director_aggro", the enrage scream, sprint, ground slams that shock the player, and killing a player
//     he walks over.] Those three funcs are replaced by ones that never notify "activation_damage", his hits on
//     players are stopped before the retail damage function (so no "hit_player"), and every tick sends
//     "disable_activation", which ends any director_zombie_check_for_activation / delayed activation thread the map
//     starts again (leaving the water, Human Gun calm-down, revive). If he were ever found angry anyway, he is put
//     back to his calm walk as the retail calm-down does (is_activated false, "director_calmed", sprint2walk).
//   - gunfire does nothing: takedamage is off, so shots do no damage and send no "damage" notify (no light flicker,
//     no scream in the water, no defeat, no knife shock). The Human Gun does nothing to him either.
//   - he never swings at a player (cant_melee, read by animscripts\zombie_combat TryMelee), and any damage he would
//     still deal (melee, director_melee_miss, the walk-over kill) is 0, as is the electric shock that comes with it
//     (player_damage_watcher runs inside the retail damage function, which is not called).
//   - unchanged: he still walks after the nearest player, comes and goes through the water, and buffs nearby
//     zombies (speed / electric); an electrified ordinary zombie's hit still shocks as in retail.
// How, astronaut:
//   - no headbutt: the grab that freezes the player, takes a perk, leaves 1 health and teleports him away is started
//     by astro_zombie_headbutt_think only after next_headbutt_time, which is kept 10 minutes ahead (and
//     level.astro_headbutt_delay is raised, so a new astronaut never gets the first 2 s either).
//   - no hits (cant_melee), and any damage he would still deal is 0.
//   - gunfire does nothing (takedamage off), so he is never killed and never sets off his death blast.
//   - unchanged: he still spawns, walks after the nearest player and makes his sound.
// Both: the retail "zombie exploit" failsafe (maps\_zombiemode_spawner zombie_damage_failsafe) kills a player an AI
// has touched without moving for 5 s, with no attacker; a calm boss leaning on a player would trigger it, so such a
// hit is stopped while one of these bosses is touching that player.
//
// Dvars (optional): vita_harmless_shootable 1 = they take damage as in retail (Romero can still be beaten for his
// power-ups and leaves without getting angry; the astronaut can be killed, without his death blast);
// vita_harmless_log 1 = log every stopped hit to games_mp.log.
// If level.overridePlayerDamage is not set when the map starts, the hits are not stopped (logged), the rest still works.

start( who )
{
	if ( !IsDefined( level.harmless ) )
	{
		level.harmless = [];
	}
	level.harmless[who] = true;
	if ( IsDefined( level.harmless_started ) )
	{
		return;
	}
	level.harmless_started = true;

	// let every selected modifier's hook run and maps\_zombiemode::main() finish first
	waittillframeend;

	level.harmless_shootable = GetDvarInt( #"vita_harmless_shootable" ) > 0;
	level.harmless_log = GetDvarInt( #"vita_harmless_log" ) > 0;
	level.harmless_ents = [];

	if ( IsDefined( level.overridePlayerDamage ) )
	{
		level.harmless_retail_damage = level.overridePlayerDamage;
		level.overridePlayerDamage = ::player_damage;
	}
	else
	{
		LogPrint( "harmless: level.overridePlayerDamage is not set: their hits are not stopped\n" );
	}

	on = "";
	if ( flag_on( level.harmless["romero"] ) )
	{
		on += " romero";
	}
	if ( flag_on( level.harmless["astro"] ) )
	{
		on += " astro";
	}
	if ( level.harmless_shootable )
	{
		on += " (shootable)";
	}
	LogPrint( "harmless: on" + on + "\n" );

	level thread watch();
}


flag_on( v )
{
	return IsDefined( v ) && v;
}


// the boss a modifier makes harmless, or false
is_harmless( ent )
{
	if ( !IsDefined( ent ) || !IsDefined( ent.animname ) )
	{
		return false;
	}
	if ( ent.animname == "director_zombie" )
	{
		return flag_on( level.harmless["romero"] );
	}
	if ( ent.animname == "astro_zombie" )
	{
		return flag_on( level.harmless["astro"] );
	}
	return false;
}


// level.overridePlayerDamage: runs before the retail player_damage_override (and before any other mod's wrapper that
// was installed earlier, e.g. Zombie Hits, which this one then calls for every other hit)
player_damage( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, modelIndex, psOffsetTime )
{
	if ( is_harmless( eAttacker ) || is_harmless( eInflictor ) )
	{
		if ( level.harmless_log )
		{
			who = "inflictor";
			if ( is_harmless( eAttacker ) )
			{
				who = eAttacker.animname;
			}
			LogPrint( "harmless: stopped a hit of " + iDamage + " (" + sMeansOfDeath + ") from " + who + "\n" );
		}
		return 0;
	}
	if ( !IsDefined( eAttacker ) && IsDefined( self.health ) && iDamage >= self.health + 1000 && touched_by_harmless( self ) )
	{
		if ( level.harmless_log )
		{
			LogPrint( "harmless: stopped the touch failsafe kill (" + iDamage + ")\n" );
		}
		return 0;
	}
	return self [[ level.harmless_retail_damage ]]( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, modelIndex, psOffsetTime );
}


touched_by_harmless( player )
{
	for ( i = 0; i < level.harmless_ents.size; i++ )
	{
		e = level.harmless_ents[i];
		if ( IsDefined( e ) && IsAlive( e ) && e IsTouching( player ) )
		{
			return true;
		}
	}
	return false;
}


// every 0.1 s: find the bosses and keep them harmless (the retail scripts set some of these fields again on spawn,
// on re-entering the map, after a Human Gun hit...)
watch()
{
	for ( ;; )
	{
		if ( flag_on( level.harmless["astro"] ) && IsDefined( level.astro_headbutt_delay ) && level.astro_headbutt_delay < 600000 )
		{
			level.astro_headbutt_delay = 600000;
		}

		ents = [];
		ai = GetAiSpeciesArray( "axis", "all" );
		for ( i = 0; i < ai.size; i++ )
		{
			if ( !IsDefined( ai[i] ) || !IsAlive( ai[i] ) || !is_harmless( ai[i] ) )
			{
				continue;
			}
			if ( ai[i].animname == "director_zombie" )
			{
				ai[i] romero_tick();
			}
			else
			{
				ai[i] astro_tick();
			}
			ents[ents.size] = ai[i];
		}
		level.harmless_ents = ents;

		wait( 0.1 );
	}
}


romero_tick()
{
	if ( !IsDefined( self.harmless_seen ) )
	{
		self.harmless_seen = true;
		LogPrint( "harmless: Romero found, made harmless\n" );
	}

	self.actor_full_damage_func = ::romero_full_damage;
	self.non_attacker_func = ::romero_non_attacker;
	self.tesla_damage_func = ::romero_tesla_damage;
	self.humangun_hit_response = ::romero_humangun_hit_response;
	self.cant_melee = true;
	if ( !level.harmless_shootable )
	{
		self.takedamage = false;
	}

	// ends director_zombie_check_for_activation, director_activation_damage / _hit_player and
	// director_delayed_activation: the only ways he gets angry
	self notify( "disable_activation" );

	// should never happen; leaving / entering the map and his defeat set is_activated themselves
	if ( flag_on( self.is_activated ) && !flag_on( self.leaving_level ) && !flag_on( self.entering_level )
		&& !flag_on( self.defeated ) && !flag_on( self.performing_activation ) )
	{
		LogPrint( "harmless: Romero was angry, calmed\n" );
		self.is_activated = false;
		self notify( "director_calmed" );
		if ( !flag_on( self.is_traversing ) )
		{
			self.sprint2walk = true;
			self notify( "director_run_change" );
		}
	}
}


// retail director_full_damage without the "activation_damage" notify (only reached with vita_harmless_shootable 1)
romero_full_damage( inflictor, attacker, damage, flags, meansofdeath, weapon, vpoint, vdir, sHitLoc, modelIndex, psOffsetTime )
{
	if ( sHitLoc == "head" || sHitLoc == "helmet" || sHitLoc == "neck" )
	{
		return damage;
	}

	switch ( weapon )
	{
	case "aug_acog_mk_upgraded_zm":
	case "commando_upgraded_zm":
		damage *= 4.75;
		break;

	case "galil_upgraded_zm":
	case "fnfal_upgraded_zm":
		damage *= 3.5;
		break;

	case "famas_upgraded_zm":
		damage *= 9.25;
		break;

	case "zombie_nesting_doll_single":
		damage /= 20;
		break;
	}

	return damage;
}


// retail director_non_attacker without the "activation_damage" notify
romero_non_attacker( damage, weapon )
{
	return damage;
}


// retail director_tesla_damage without the "activation_damage" notify
romero_tesla_damage( origin, player )
{
	self.zombie_tesla_hit = false;
}


// the Human Gun does nothing to him (retail: calms him, or sends him into the water)
romero_humangun_hit_response( upgraded )
{
}


astro_tick()
{
	if ( !IsDefined( self.harmless_seen ) )
	{
		self.harmless_seen = true;
		LogPrint( "harmless: astronaut found, made harmless\n" );
		if ( level.harmless_shootable )
		{
			self.deathFunction = ::astro_die_quietly;
		}
	}

	self.cant_melee = true;
	self.next_headbutt_time = GetTime() + 600000;
	if ( !level.harmless_shootable )
	{
		self.takedamage = false;
	}
}


// retail astro_zombie_die without astro_player_pulse (the blast that throws nearby players); only with
// vita_harmless_shootable 1
astro_die_quietly()
{
	PlayFxOnTag( level._effect[ "astro_explosion" ], self, "J_SpineLower" );
	self stoploopsound( 1 );
	self playsound( "evt_astro_zombie_explo" );

	self thread astro_hide();

	level.num_astro_zombies--;
	level.next_astro_round = level.round_number + RandomIntRange( level.min_astro_round_wait, level.max_astro_round_wait + 1 );
	level.zombie_total_update = false;

	return self maps\_zombiemode_spawner::zombie_death_animscript();
}


astro_hide()
{
	self endon( "death" );

	self SetPlayerCollision( 0 );
	self thread maps\_zombiemode_spawner::zombie_eye_glow_stop();
	wait_network_frame();
	self Hide();
}


wait_network_frame()
{
	maps\_utility::wait_network_frame();
}
