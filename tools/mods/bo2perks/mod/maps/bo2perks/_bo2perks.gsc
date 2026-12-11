// BO2 PERKS - not part of the original game. Widow's Wine, Electric Cherry and Vulture Aid (Black Ops II / III perks) on the original
// maps: Electric Cherry stands where Mule Kick would (every map has a Mule Kick spot), Vulture Aid where Deadshot
// Daiquiri stands (Call of the Dead, Shangri-La, Moon) or, on the maps without Deadshot, next to Electric Cherry.
// Widow's Wine (4000 points) stands beside Electric Cherry, on a free spot of its row. Mule Kick and Deadshot are gone. The machines, bottles, HUD icons, effects and sounds come from this mod's mod.ff:
// the user's own converted Nuketown Zombies custom map zone, cut down by tools/mods/slim_mod_zone.py to these assets
// (nothing in it replaces one of the game's own). Written for this port; behaviour follows Black Ops II:
//   Electric Cherry: reloading sends out an electric blast - the emptier the magazine, the bigger (32 to 128 units,
//     up to 1045 damage); reloads in quick succession hit fewer zombies (all, 8, 4, 2, then none until 3 s after a
//     reload). Going down sets off a big blast (500 units, 1000 damage, up to 10 zombies).
//   Widow's Wine: a zombie's melee hit on you sets off a web burst (every 5 s at most): zombies within 175 units are
//     webbed for 16 s (half speed, walking, 10 points over the time) and take a little damage; your frag grenades do the
//     same where they land. Follows the Nuketown Zombies map's own script.
//   Vulture Aid: icons over the perk machines, the mystery box, Pack-a-Punch and the wall weapons; zombies may drop
//     (20%) points (10 / 20), some ammo for the gun in hand (a tenth of a magazine) or a green stink cloud - standing
//     in it, zombies lose track of you. Drops are seen and picked up only by the Vulture Aid player, max 10 at once.
// The perks are this script's own (no engine specialty: SetPerk would also switch on a multiplayer perk's effect):
// player.bo2perks[ name ]. They count toward the 4-perk limit (player.num_perks) and are lost when going down.
// Log: games_mp.log lines "bo2perks: ...".

#include maps\_utility;
#include common_scripts\utility;
#include maps\_zombiemode_utility;

main_start()
{
	if ( IsDefined( level.bo2perks ) )
	{
		return;
	}
	level.bo2perks = [];
	add_perk( "cherry", "Electric Cherry", 2000, "p6_zm_vending_electric_cherry_off", "p6_zm_vending_electric_cherry_on",
		"specialty_cherry_zombies", 8, "mus_perks_cherry_sting", "mus_perks_cherry_jingle", "revive_light" );
	add_perk( "vulture", "Vulture Aid", 3000, "bo2_zombie_vending_vultureaid", "bo2_zombie_vending_vultureaid_on",
		"specialty_vulture_zombies", 9, "mus_perks_vulture_sting", "mus_perks_vulture_jingle", "jugger_light" );

	add_perk( "widows", "Widow's Wine", 4000, "bo3_p7_zm_vending_widows_wine_off", "bo3_p7_zm_vending_widows_wine_on",
		"specialty_widowswine_zombies", 10, "mus_perks_widowswine_sting", "mus_perks_widowswine_jingle", "doubletap_light" );

	PrecacheItem( "zombie_perk_bottle" );
	PrecacheModel( "collision_geo_64x64x256" );
	PrecacheModel( "bo2_p6_zm_perk_vulture_points" );
	PrecacheModel( "bo2_p6_zm_perk_vulture_ammo" );
	PrecacheModel( "tag_origin" );
	PrecacheShader( "specialty_vulture_zombies_glow" );

	// effects: 8, plus Vulture Aid's 11 icons. A map near the engine's limit of effects (G_FindConfigstringIndex overflow:
	// a fatal error at load; Shangri-La, measured in Vita3K) gets 3 (one shock for every Electric Cherry blast, the
	// drops' glow, the stink cloud) and no icons. dvar bo2perks_fx: 2 full, 1 those 3, 0 none
	fx = 2;
	if ( is_fx_tight_map() )
	{
		fx = 1;
	}
	if ( GetDvar( #"bo2perks_fx" ) != "" )
	{
		fx = GetDvarInt( #"bo2perks_fx" );
	}
	level.bo2perks_fx_level = fx;
	if ( fx >= 1 )
	{
		level._effect[ "bo2p_cherry_large" ] = LoadFX( "electric_cherry/fx_electric_cherry_shock_large" );
		level._effect[ "bo2p_vulture_glow" ] = LoadFX( "vulture/fx_vulture_powerup" );
		level._effect[ "bo2p_vulture_mist" ] = LoadFX( "vulture/fx_vulture_mist" );
		level._effect[ "bo2p_cherry_small" ] = level._effect[ "bo2p_cherry_large" ];
		level._effect[ "bo2p_cherry_medium" ] = level._effect[ "bo2p_cherry_large" ];
		level._effect[ "bo2p_web_burst" ] = LoadFX( "widowswine/fx_widows_wine_explode" );
		level._effect[ "bo2p_web_zombie" ] = LoadFX( "widowswine/fx_widows_wine_zombie" );
	}
	if ( fx >= 2 )
	{
		level._effect[ "bo2p_cherry_shock" ] = LoadFX( "electric_cherry/fx_electric_cherry_shock" );
		level._effect[ "bo2p_cherry_death" ] = LoadFX( "electric_cherry/fx_electric_cherry_shock_death" );
		level._effect[ "bo2p_cherry_small" ] = LoadFX( "electric_cherry/fx_electric_cherry_shock_small" );
		level._effect[ "bo2p_cherry_medium" ] = LoadFX( "electric_cherry/fx_electric_cherry_shock_medium" );
		level._effect[ "bo2p_vulture_mist_end" ] = LoadFX( "vulture/fx_vulture_mist_disperse" );
	}
	// Vulture Aid's icons are 11 more effects: a map near the engine's effects limit (G_FindConfigstringIndex overflow,
	// a fatal error at load) goes without them - Shangri-La measured; dvar bo2perks_icons 0 / 1 overrides
	level.bo2perks_icon_fx = [];
	icons = fx >= 2;
	if ( GetDvar( #"bo2perks_icons" ) != "" )
	{
		icons = GetDvarInt( #"bo2perks_icons" ) != 0;
	}
	if ( icons )
	{
		icon_fx( "box", "vulture/fx_vulture_box" );
		icon_fx( "pap", "vulture/fx_vulture_pap" );
		icon_fx( "wall", "vulture/fx_vulture_rifle" );
		icon_fx( "specialty_quickrevive", "vulture/fx_vulture_revive" );
		icon_fx( "specialty_fastreload", "vulture/fx_vulture_speed" );
		icon_fx( "specialty_armorvest", "vulture/fx_vulture_jugg" );
		icon_fx( "specialty_rof", "vulture/fx_vulture_double" );
		icon_fx( "specialty_longersprint", "vulture/fx_vulture_stamin" );
		icon_fx( "specialty_flakjacket", "vulture/fx_vulture_phd" );
		icon_fx( "cherry", "vulture/fx_vulture_cherry" );
		icon_fx( "vulture", "vulture/fx_vulture_vulture" );
		icon_fx( "widows", "vulture/fx_vulture_widow" );
	}

	// where they stand: Mule Kick's spot (maps\_zombiemode.gsc init_additionalprimaryweapon_machine_locations, which
	// ran before this; maps\_zombiemode_ffotd.gsc may have switched it off by now, so the same table is here) and Deadshot's
	spot = mule_kick_spot();
	level.zombie_additionalprimaryweapon_machine_origin = undefined; // no Mule Kick (perks init places none)
	if ( IsDefined( spot ) )
	{
		level.bo2perks[ "cherry" ].origin = spot[ "origin" ];
		level.bo2perks[ "cherry" ].angles = spot[ "angles" ];
		level.bo2perks[ "cherry" ].clip_origin = spot[ "clip_origin" ];
		level.bo2perks[ "cherry" ].clip_angles = spot[ "clip_angles" ];
	}
	take_deadshot_spot();

	if ( !IsDefined( level.zombie_vars ) )
	{
		level.zombie_vars = [];
	}
	maps\_zombiemode_spawner::register_zombie_death_animscript_callback( ::zombie_died );
}


main_end()
{
	if ( !IsDefined( level.bo2perks ) || IsDefined( level.bo2perks_started ) )
	{
		return;
	}
	level.bo2perks_started = true;
	level thread place_machines();
	level thread on_player_connect();
}


add_perk( name, title, cost, model_off, model_on, shader, bottle, sting, jingle, light )
{
	p = SpawnStruct();
	p.name = name;
	p.title = title;
	p.cost = cost;
	p.model_off = model_off;
	p.model_on = model_on;
	p.shader = shader;
	p.bottle = bottle;
	p.sting = sting;
	p.jingle = jingle;
	p.light = light;
	level.bo2perks[ name ] = p;
	PrecacheModel( model_off );
	PrecacheModel( model_on );
	PrecacheShader( shader );
}


play_fx( name, origin )
{
	if ( IsDefined( level._effect[ name ] ) )
	{
		PlayFX( level._effect[ name ], origin );
	}
}


fx_on_tag( name, ent, tag )
{
	if ( IsDefined( level._effect[ name ] ) )
	{
		PlayFXOnTag( level._effect[ name ], ent, tag );
	}
}


is_fx_tight_map()
{
	switch ( ToLower( GetDvar( #"mapname" ) ) )
	{
	case "zombie_temple":
		return true;
	}
	return false;
}


icon_fx( key, fx )
{
	level.bo2perks_icon_fx[ key ] = LoadFX( fx );
}


mule_kick_spot()
{
	s = [];
	switch ( ToLower( GetDvar( #"mapname" ) ) )
	{
	case "zombie_theater":
		s[ "origin" ] = (1172.4, -359.7, 320); s[ "angles" ] = (0, 90, 0);
		s[ "clip_origin" ] = (1160, -360, 448); s[ "clip_angles" ] = (0, 0, 0);
		break;
	case "zombie_pentagon":
		s[ "origin" ] = (-1081.4, 1496.9, -512); s[ "angles" ] = (0, 162.2, 0);
		s[ "clip_origin" ] = (-1084, 1489, -448); s[ "clip_angles" ] = (0, 341.4, 0);
		break;
	case "zombie_cosmodrome":
		s[ "origin" ] = (420.8, 1359.1, 55); s[ "angles" ] = (0, 270, 0);
		s[ "clip_origin" ] = (436, 1359, 177); s[ "clip_angles" ] = (0, 0, 0);
		break;
	case "zombie_coast":
		s[ "origin" ] = (2424.4, -2884.3, 314); s[ "angles" ] = (0, 231.6, 0);
		s[ "clip_origin" ] = (2435, -2893, 439); s[ "clip_angles" ] = (0, 322.2, 0);
		break;
	case "zombie_temple":
		s[ "origin" ] = (-1352.9, -1437.2, -485); s[ "angles" ] = (0, 297.8, 0);
		s[ "clip_origin" ] = (-1342, -1431, -361); s[ "clip_angles" ] = (0, 28.8, 0);
		break;
	case "zombie_moon":
		s[ "origin" ] = (1480.8, 3450, -65); s[ "angles" ] = (0, 180, 0);
		break;
	case "zombie_cod5_prototype":
		s[ "origin" ] = (-160, -528, 1); s[ "angles" ] = (0, 0, 0);
		s[ "clip_origin" ] = (-162, -517, 17); s[ "clip_angles" ] = (0, 0, 0);
		break;
	case "zombie_cod5_asylum":
		s[ "origin" ] = (-91, 540, 64); s[ "angles" ] = (0, 90, 0);
		s[ "clip_origin" ] = (-103, 540, 92); s[ "clip_angles" ] = (0, 0, 0);
		break;
	case "zombie_cod5_sumpf":
		s[ "origin" ] = (9565, 327, -529); s[ "angles" ] = (0, 90, 0);
		s[ "clip_origin" ] = (9555, 327, -402); s[ "clip_angles" ] = (0, 0, 0);
		break;
	case "zombie_cod5_factory":
		s[ "origin" ] = (-1089, -1366, 67); s[ "angles" ] = (0, 90, 0);
		s[ "clip_origin" ] = (-1100, -1365, 70); s[ "clip_angles" ] = (0, 0, 0);
		break;
	default:
		return undefined;
	}
	return s;
}


// Deadshot's machine goes (its buy trigger and model; its collision stays for Vulture Aid), Vulture Aid takes its place
take_deadshot_spot()
{
	triggers = GetEntArray( "zombie_vending", "targetname" );
	for ( i = 0; i < triggers.size; i++ )
	{
		if ( !IsDefined( triggers[i].script_noteworthy ) || triggers[i].script_noteworthy != "specialty_deadshot" )
		{
			continue;
		}
		if ( IsDefined( triggers[i].target ) )
		{
			ents = GetEntArray( triggers[i].target, "targetname" );
			for ( j = 0; j < ents.size; j++ )
			{
				if ( IsDefined( ents[j].script_noteworthy ) && ents[j].script_noteworthy == "clip" )
				{
					continue;
				}
				level.bo2perks[ "vulture" ].origin = ents[j].origin;
				level.bo2perks[ "vulture" ].angles = ents[j].angles;
				level.bo2perks[ "vulture" ].from_deadshot = true;
				ents[j] Delete();
			}
		}
		triggers[i] Delete();
	}
}


// ---- machines

place_machines()
{
	cherry = level.bo2perks[ "cherry" ];
	vulture = level.bo2perks[ "vulture" ];
	if ( IsDefined( cherry.origin ) && !IsDefined( vulture.origin ) )
	{
		find_spot_beside( vulture, cherry );
	}
	widows = level.bo2perks[ "widows" ];
	if ( !IsDefined( widows.origin ) )
	{
		if ( IsDefined( cherry.origin ) )
		{
			find_spot_beside( widows, cherry );
		}
		else if ( IsDefined( vulture.origin ) )
		{
			find_spot_beside( widows, vulture );
		}
	}
	keys = GetArrayKeys( level.bo2perks );
	for ( i = 0; i < keys.size; i++ )
	{
		p = level.bo2perks[ keys[i] ];
		if ( !IsDefined( p.origin ) )
		{
			LogPrint( "bo2perks: no spot for " + p.title + " on " + level.script + "\n" );
			continue;
		}
		place_machine( p );
		LogPrint( "bo2perks: " + p.title + " at " + p.origin + " angles " + p.angles + " on " + level.script + "\n" );
	}
}


// a spot near the other machine for a map without its own: along its row first (its sides, then further out), then a
// step forward or back - on a floor at the same height, with room for a machine, room in front of it to buy, and an
// open line to the other machine
find_spot_beside( p, other )
{
	right = AnglesToRight( other.angles );
	fwd = AnglesToForward( other.angles ) * -1; // (a perk machine model's front, where the player stands: its -X side)
	sides = [];
	sides[0] = 56; sides[1] = -56; sides[2] = 112; sides[3] = -112; sides[4] = 168; sides[5] = -168;
	fronts = [];
	fronts[0] = 0; fronts[1] = 32; fronts[2] = -24; fronts[3] = 72;
	corners = [];
	corners[0] = (14, 20, 12); corners[1] = (14, -20, 12); corners[2] = (-14, 20, 12); corners[3] = (-14, -20, 12);
	corners[4] = (14, 20, 84); corners[5] = (-14, -20, 84);
	for ( pass = 0; pass < 2; pass++ ) // second pass (small maps, Nacht): the room in front and the wall between not required
	{
	for ( f = 0; f < fronts.size; f++ )
	{
		for ( i = 0; i < sides.size; i++ )
		{
			at = other.origin + right * sides[i] + fwd * fronts[f];
			ground = BulletTrace( at + (0, 0, 40), at - (0, 0, 64), false, undefined );
			why = "";
			if ( ground[ "fraction" ] >= 1 || ground[ "fraction" ] <= 0 )
			{
				why = "no floor";
			}
			else
			{
				at = ground[ "position" ];
				if ( Abs( at[2] - other.origin[2] ) > 24 )
				{
					why = "floor height " + int( at[2] - other.origin[2] );
				}
			}
			keys = GetArrayKeys( level.bo2perks );
			for ( q = 0; q < keys.size && why == ""; q++ )
			{
				o = level.bo2perks[ keys[q] ];
				if ( IsDefined( o.origin ) && o != p && Distance2D( o.origin, at ) < 52 )
				{
					why = "taken by " + o.title;
				}
			}
			for ( c = 0; c < corners.size && why == ""; c++ )
			{
				k = corners[c];
				pt = at + fwd * k[0] + right * k[1] + (0, 0, k[2]);
				if ( !BulletTracePassed( at + (0, 0, k[2]), pt, false, undefined ) )
				{
					why = "no room (corner " + c + ")";
				}
			}
			if ( why == "" && pass == 0 && !BulletTracePassed( at + (0, 0, 48), at + fwd * 72 + (0, 0, 48), false, undefined ) )
			{
				why = "no room in front";
			}
			if ( why == "" && pass == 0 && !BulletTracePassed( other.origin + fwd * 40 + (0, 0, 48), at + fwd * 40 + (0, 0, 48), false, undefined ) )
			{
				why = "wall between";
			}
			if ( why == "" )
			{
				p.origin = at;
				p.angles = other.angles;
				LogPrint( "bo2perks: " + p.title + " beside " + other.title + ": side " + sides[i] + " front " + fronts[f] + "\n" );
				return;
			}
			if ( GetDvarInt( #"bo2perks_debug" ) )
			{
				LogPrint( "bo2perks: spot side " + sides[i] + " front " + fronts[f] + ": " + why + "\n" );
			}
		}
	}
	}
}


place_machine( p )
{
	machine = Spawn( "script_model", p.origin );
	machine.angles = p.angles;
	machine SetModel( p.model_off );
	machine.targetname = "bo2perks_machine";
	p.machine = machine;
	if ( IsDefined( p.clip_origin ) )
	{
		clip = Spawn( "script_model", p.clip_origin );
		clip.angles = p.clip_angles;
		clip SetModel( "collision_geo_64x64x256" );
		clip Hide();
	}
	else if ( !is_true( p.from_deadshot ) )
	{
		clip = Spawn( "script_model", p.origin + (0, 0, 128) );
		clip.angles = p.angles;
		clip SetModel( "collision_geo_64x64x256" );
		clip Hide();
	}
	trig = Spawn( "trigger_radius_use", p.origin + (0, 0, 30), 0, 20, 70 );
	trig.targetname = "bo2perks_vending";
	trig.script_noteworthy = p.name;
	trig.script_sound = p.jingle;
	trig.script_label = p.sting;
	p.trigger = trig;
	trig thread machine_think( p );
}


machine_think( p )
{
	self SetCursorHint( "HINT_NOICON" );
	self UseTriggerRequireLookAt();
	if ( "zombie_cod5_prototype" != level.script && "zombie_cod5_sumpf" != level.script )
	{
		self SetHintString( &"ZOMBIE_NEED_POWER" );
		flag_wait( "power_on" );
	}
	wait 3;
	p.machine SetModel( p.model_on );
	p.machine Vibrate( (0, -100, 0), 0.3, 0.4, 3 );
	p.machine PlaySound( "zmb_perks_power_on" );
	p.machine thread light_fx( p.light );
	p.powered = true;
	LogPrint( "bo2perks: " + p.title + " powered\n" );
	self SetHintString( "Hold [{+activate}] to buy " + p.title + " [Cost: " + p.cost + "]" );
	self thread maps\_zombiemode_audio::perks_a_cola_jingle_timer();
	hum = Spawn( "script_origin", self.origin );
	hum PlayLoopSound( "zmb_perks_machine_loop" );
	self thread hide_from_owners( p.name );

	for ( ;; )
	{
		self waittill( "trigger", player );
		if ( player maps\_laststand::player_is_in_laststand() || is_true( player.intermission ) || player in_revive_trigger() )
		{
			continue;
		}
		if ( player IsThrowingGrenade() || player IsSwitchingWeapons() || player is_drinking() )
		{
			wait 0.1;
			continue;
		}
		if ( player has_bo2perk( p.name ) )
		{
			self PlaySound( "deny" );
			player maps\_zombiemode_audio::create_and_play_dialog( "general", "perk_deny", undefined, 1 );
			continue;
		}
		if ( player.score < p.cost )
		{
			self PlaySound( "evt_perk_deny" );
			player maps\_zombiemode_audio::create_and_play_dialog( "general", "perk_deny", undefined, 0 );
			continue;
		}
		if ( player.num_perks >= 4 )
		{
			self PlaySound( "evt_perk_deny" );
			player maps\_zombiemode_audio::create_and_play_dialog( "general", "sigh" );
			continue;
		}
		PlaySoundAtPosition( "evt_bottle_dispense", self.origin );
		player maps\_zombiemode_score::minus_to_player_score( p.cost );
		self thread maps\_zombiemode_audio::play_jingle_or_stinger( self.script_label );
		gun = player bottle_begin( p );
		player waittill_any( "fake_death", "death", "player_downed", "weapon_change_complete" );
		player bottle_end( gun );
		if ( player maps\_laststand::player_is_in_laststand() || is_true( player.intermission ) )
		{
			continue;
		}
		player thread give_bo2perk( p.name );
	}
}


light_fx( fx )
{
	wait 3;
	if ( IsDefined( level._effect[ fx ] ) )
	{
		PlayFXOnTag( level._effect[ fx ], self, "tag_origin" );
	}
}


hide_from_owners( name )
{
	for ( ;; )
	{
		players = get_players();
		for ( i = 0; i < players.size; i++ )
		{
			if ( DistanceSquared( players[i].origin, self.origin ) < 128 * 128 )
			{
				self SetInvisibleToPlayer( players[i], players[i] has_bo2perk( name ) || players[i] in_revive_trigger() );
			}
		}
		wait 0.1;
	}
}


// the drink: maps\_zombiemode_perks.gsc perk_give_bottle_begin / _end with the mod's bottle (zombie_perk_bottle: one
// gun model per perk)
bottle_begin( p )
{
	self increment_is_drinking();
	self AllowLean( false );
	self AllowAds( false );
	self AllowSprint( false );
	self AllowCrouch( true );
	self AllowProne( false );
	self AllowMelee( false );
	wait 0.05;
	if ( self GetStance() == "prone" )
	{
		self SetStance( "crouch" );
	}
	gun = self GetCurrentWeapon();
	self GiveWeapon( "zombie_perk_bottle", p.bottle );
	self SwitchToWeapon( "zombie_perk_bottle" );
	return gun;
}


bottle_end( gun )
{
	self AllowLean( true );
	self AllowAds( true );
	self AllowSprint( true );
	self AllowProne( true );
	self AllowMelee( true );
	self TakeWeapon( "zombie_perk_bottle" );
	if ( self maps\_laststand::player_is_in_laststand() || is_true( self.intermission ) )
	{
		return;
	}
	if ( self is_multiple_drinking() )
	{
		self decrement_is_drinking();
		return;
	}
	else if ( gun != "none" && !is_placeable_mine( gun ) && !is_equipment( gun ) )
	{
		self SwitchToWeapon( gun );
		if ( is_melee_weapon( gun ) )
		{
			self decrement_is_drinking();
			return;
		}
	}
	else
	{
		primaries = self GetWeaponsListPrimaries();
		if ( IsDefined( primaries ) && primaries.size > 0 )
		{
			self SwitchToWeapon( primaries[0] );
		}
	}
	self waittill( "weapon_change_complete" );
	if ( !self maps\_laststand::player_is_in_laststand() && !is_true( self.intermission ) )
	{
		self decrement_is_drinking();
	}
}


// ---- the perks on a player

on_player_connect()
{
	for ( ;; )
	{
		level waittill( "connected", player );
		player.bo2perks = [];
	}
}


has_bo2perk( name )
{
	return IsDefined( self.bo2perks ) && is_true( self.bo2perks[ name ] );
}


give_bo2perk( name )
{
	p = level.bo2perks[ name ];
	if ( !IsDefined( self.bo2perks ) )
	{
		self.bo2perks = [];
	}
	self.bo2perks[ name ] = true;
	self.num_perks++;
	self SetBlur( 4, 0.1 );
	wait 0.1;
	self SetBlur( 0, 0.1 );
	// HUD: the game's perk row (maps\_zombiemode_perks.gsc perk_hud_create), so the next perk's icon goes after it
	if ( !IsDefined( self.perk_hud ) )
	{
		self.perk_hud = [];
	}
	hud = create_simple_hud( self );
	hud.foreground = true;
	hud.sort = 1;
	hud.hidewheninmenu = false;
	hud.alignX = "left";
	hud.alignY = "bottom";
	hud.horzAlign = "user_left";
	hud.vertAlign = "user_bottom";
	hud.x = self.perk_hud.size * 30;
	hud.y = hud.y - 70;
	hud.alpha = 1;
	hud SetShader( p.shader, 24, 24 );
	self.perk_hud[ "bo2perks_" + name ] = hud;
	self.stats[ "perks" ]++;
	LogPrint( "bo2perks: " + self.playername + " bought " + p.title + " (" + self.num_perks + " perks)\n" );
	if ( name == "cherry" )
	{
		self thread cherry_reloads();
	}
	else if ( name == "vulture" )
	{
		self thread vulture_mist_watch();
		level thread vulture_icons_update();
	}
	else if ( name == "widows" )
	{
		self thread widows_melee();
		self thread widows_grenades();
	}
	self thread lose_on_down( name );
}


lose_on_down( name )
{
	self endon( "disconnect" );
	result = self waittill_any_return( "fake_death", "death", "player_downed", "bo2perks_" + name + "_stop" );
	if ( name == "cherry" && result == "player_downed" )
	{
		self thread cherry_blast( 1, 500, 1000, 10, "bo2p_cherry_large" ); // the last-stand blast
		LogPrint( "bo2perks: Electric Cherry last-stand blast\n" );
	}
	self.bo2perks[ name ] = undefined;
	self.num_perks--;
	if ( IsDefined( self.perk_hud[ "bo2perks_" + name ] ) )
	{
		self.perk_hud[ "bo2perks_" + name ] destroy_hud();
		self.perk_hud[ "bo2perks_" + name ] = undefined;
	}
	self notify( "bo2perks_lost_" + name );
	if ( name == "vulture" )
	{
		self.ignoreme = false;
		self SetBlur( 0, 0.1 );
		level thread vulture_icons_update();
	}
}


// ---- Widow's Wine (follows the Nuketown Zombies map's own script, here without the grenade weapon / machine)

// a zombie's melee hit on the player: "damage" with MOD_MELEE
widows_melee()
{
	self endon( "disconnect" );
	self endon( "bo2perks_lost_widows" );
	for ( ;; )
	{
		self waittill( "damage", amount, attacker, direction, point, mod );
		if ( !IsDefined( mod ) || mod != "MOD_MELEE" || !IsDefined( attacker ) || IsPlayer( attacker ) )
		{
			continue;
		}
		if ( IsDefined( self.bo2perks_web_wait ) && GetTime() < self.bo2perks_web_wait )
		{
			continue;
		}
		self.bo2perks_web_wait = GetTime() + 5000;
		LogPrint( "bo2perks: Widow's Wine web burst (melee)\n" );
		self thread widows_burst( self.origin, 175 );
	}
}


// the player's frag grenades: webbed where it lands (the grenade is left alone and explodes as always)
widows_grenades()
{
	self endon( "disconnect" );
	self endon( "bo2perks_lost_widows" );
	for ( ;; )
	{
		self waittill( "grenade_fire", grenade, weapon_name );
		if ( !IsDefined( grenade ) || !IsDefined( weapon_name ) || !IsSubStr( weapon_name, "grenade" ) )
		{
			continue;
		}
		if ( IsSubStr( weapon_name, "monkey" ) || IsSubStr( weapon_name, "claymore" ) )
		{
			continue;
		}
		self thread widows_grenade_watch( grenade );
	}
}


widows_grenade_watch( grenade )
{
	last = grenade.origin;
	for ( i = 0; i < 100; i++ ) // 5 s at most
	{
		wait 0.05;
		if ( !IsDefined( grenade ) )
		{
			break;
		}
		last = grenade.origin;
	}
	LogPrint( "bo2perks: Widow's Wine web burst (grenade)\n" );
	self thread widows_burst( last, 175 );
}


widows_burst( origin, range )
{
	Earthquake( 0.6, 0.5, origin, range );
	play_fx( "bo2p_web_burst", origin );
	self PlaySound( "mx_widows_explode" );
	zombies = get_array_of_closest( origin, GetAiSpeciesArray( "axis", "all" ), undefined, undefined, range );
	webbed = 0;
	for ( i = 0; i < zombies.size; i++ )
	{
		z = zombies[i];
		if ( !IsDefined( z ) || !IsAlive( z ) || is_true( z.isdog ) || is_true( z.widow_stunned ) )
		{
			continue;
		}
		if ( IsDefined( z.animname ) && z.animname != "zombie" )
		{
			continue; // (bosses, the Romero, dogs, monkeys: not webbed)
		}
		z thread widows_stunned( self );
		z DoDamage( int( z.maxhealth * 0.05 ) + level.round_number + RandomIntRange( 100, 500 ), origin, self, undefined, "MOD_GRENADE" );
		webbed++;
	}
	LogPrint( "bo2perks: web burst webbed " + webbed + "\n" );
}


widows_stunned( player )
{
	self endon( "death" );
	self.widow_stunned = true;
	self.moveplaybackrate = 0.5;
	self.animplaybackrate = 0.5;
	self.traverseplaybackrate = 0.5;
	old_speed = self.zombie_move_speed;
	self maps\_zombiemode_spawner::set_zombie_run_cycle( "walk" );
	self thread widows_stunned_fx();
	self thread widows_stunned_points( player, 16, 10 );
	self waittill_any_or_timeout( 16, "death" );
	if ( !IsDefined( self ) )
	{
		return;
	}
	self.moveplaybackrate = 1;
	self.animplaybackrate = 1;
	self.traverseplaybackrate = 1;
	if ( IsDefined( old_speed ) )
	{
		self maps\_zombiemode_spawner::set_zombie_run_cycle( old_speed );
	}
	self notify( "widows_effects_over" );
	if ( IsAlive( self ) )
	{
		self.widow_stunned = undefined;
	}
}


widows_stunned_fx()
{
	self endon( "death" );
	self endon( "widows_effects_over" );
	for ( ;; )
	{
		fx_on_tag( "bo2p_web_zombie", self, "j_spinelower" );
		wait 1;
	}
}


widows_stunned_points( player, duration, max_score )
{
	self endon( "death" );
	self endon( "widows_effects_over" );
	for ( i = 0; i < max_score; i++ )
	{
		if ( IsDefined( player ) )
		{
			player maps\_zombiemode_score::add_to_player_score( 10 );
		}
		wait duration / max_score;
	}
}


// ---- Electric Cherry

cherry_reloads()
{
	self endon( "disconnect" );
	self endon( "bo2perks_lost_cherry" );
	self.cherry_chain = 0;
	for ( ;; )
	{
		self waittill( "reload_start" );
		weapon = self GetCurrentWeapon();
		size = WeaponClipSize( weapon );
		if ( size <= 0 )
		{
			continue;
		}
		left = self GetWeaponAmmoClip( weapon );
		empty = 1 - ( left / size ); // 0 full .. 1 empty
		if ( empty < 0 )
		{
			empty = 0;
		}
		self.cherry_chain++;
		limit = -1; // all
		if ( self.cherry_chain == 2 )
		{
			limit = 8;
		}
		else if ( self.cherry_chain == 3 )
		{
			limit = 4;
		}
		else if ( self.cherry_chain == 4 )
		{
			limit = 2;
		}
		else if ( self.cherry_chain > 4 )
		{
			limit = 0;
		}
		self thread cherry_chain_reset( weapon );
		radius = 32 + 96 * empty;
		damage = int( 1 + 1044 * empty );
		fx = "bo2p_cherry_small";
		if ( empty > 0.66 )
		{
			fx = "bo2p_cherry_large";
		}
		else if ( empty > 0.33 )
		{
			fx = "bo2p_cherry_medium";
		}
		if ( limit != 0 )
		{
			self thread cherry_blast( empty, radius, damage, limit, fx );
		}
	}
}


cherry_chain_reset( weapon )
{
	self notify( "bo2p_cherry_chain" );
	self endon( "bo2p_cherry_chain" );
	self endon( "disconnect" );
	self waittill_notify_or_timeout( "reload", 5 ); // (BO2: the reload's time + 3 s)
	wait 3;
	self.cherry_chain = 0;
}


cherry_blast( empty, radius, damage, limit, fx )
{
	play_fx( fx, self.origin + (0, 0, 40) );
	self PlaySound( "cherry_explode" );
	zombies = get_array_of_closest( self.origin, GetAiSpeciesArray( "axis", "all" ), undefined, undefined, radius );
	hit = 0;
	killed = 0;
	for ( i = 0; i < zombies.size; i++ )
	{
		if ( limit > 0 && hit >= limit )
		{
			break;
		}
		z = zombies[i];
		if ( !IsDefined( z ) || !IsAlive( z ) )
		{
			continue;
		}
		hit++;
		if ( damage >= z.health )
		{
			fx_on_tag( "bo2p_cherry_death", z, "J_SpineUpper" );
			z DoDamage( z.health + 666, self.origin, self, undefined, "MOD_UNKNOWN" );
			killed++;
		}
		else
		{
			fx_on_tag( "bo2p_cherry_shock", z, "J_SpineUpper" );
			z DoDamage( damage, self.origin, self, undefined, "MOD_UNKNOWN" );
		}
		wait_network_frame();
	}
	LogPrint( "bo2perks: Electric Cherry blast radius " + int( radius ) + " damage " + damage + " hit " + hit + " killed " + killed + "\n" );
}


// ---- Vulture Aid

zombie_died()
{
	if ( !IsDefined( level.bo2perks ) || is_true( self.isdog ) || !IsDefined( self.origin ) )
	{
		return false;
	}
	chance = 20;
	if ( IsDefined( level.bo2perks_drop_chance ) ) // (tests)
	{
		chance = level.bo2perks_drop_chance;
	}
	players = get_players();
	for ( i = 0; i < players.size; i++ )
	{
		if ( players[i] has_bo2perk( "vulture" ) && RandomInt( 100 ) < chance )
		{
			roll = RandomInt( 3 );
			if ( roll == 0 )
			{
				level thread vulture_drop( players[i], self.origin, "points" );
			}
			else if ( roll == 1 )
			{
				level thread vulture_drop( players[i], self.origin, "ammo" );
			}
			else
			{
				level thread vulture_mist( players[i], self.origin );
			}
			break; // one drop a zombie
		}
	}
	return false;
}


vulture_drop( player, origin, type )
{
	if ( !IsDefined( player.vulture_drops ) )
	{
		player.vulture_drops = 0;
	}
	if ( player.vulture_drops >= 10 )
	{
		return;
	}
	player.vulture_drops++;
	drop = Spawn( "script_model", origin + (0, 0, 10) );
	if ( type == "points" )
	{
		drop SetModel( "bo2_p6_zm_perk_vulture_points" );
	}
	else
	{
		drop SetModel( "bo2_p6_zm_perk_vulture_ammo" );
	}
	only_for( drop, player );
	drop PlaySound( "vulture_drop" );
	drop PlayLoopSound( "vulture_loop", 1 );
	fx_on_tag( "bo2p_vulture_glow", drop, "tag_origin" );
	drop thread spin();
	LogPrint( "bo2perks: Vulture Aid drop " + type + "\n" );
	got = false;
	for ( t = 0; t < 200; t++ ) // 20 s, blinking for the last 5
	{
		if ( !IsDefined( player ) || !player has_bo2perk( "vulture" ) )
		{
			break;
		}
		if ( DistanceSquared( player.origin, drop.origin ) < 56 * 56 && !player maps\_laststand::player_is_in_laststand() )
		{
			got = true;
			break;
		}
		if ( t >= 150 )
		{
			if ( t % 2 )
			{
				drop Hide();
			}
			else
			{
				only_for( drop, player );
			}
		}
		wait 0.1;
	}
	if ( got )
	{
		player PlaySound( "vulture_pickup" );
		if ( type == "points" )
		{
			player PlaySound( "vulture_money" );
			points = 10;
			if ( RandomInt( 2 ) )
			{
				points = 20;
			}
			player maps\_zombiemode_score::add_to_player_score( points );
			LogPrint( "bo2perks: Vulture Aid +" + points + " points\n" );
		}
		else
		{
			weapon = player GetCurrentWeapon();
			add = int( WeaponClipSize( weapon ) / 10 );
			if ( add < 1 )
			{
				add = 1;
			}
			stock = player GetWeaponAmmoStock( weapon ) + add;
			if ( stock > WeaponMaxAmmo( weapon ) )
			{
				stock = WeaponMaxAmmo( weapon );
			}
			player SetWeaponAmmoStock( weapon, stock );
			LogPrint( "bo2perks: Vulture Aid +" + add + " ammo for " + weapon + "\n" );
		}
	}
	if ( IsDefined( player ) )
	{
		player.vulture_drops--;
	}
	drop StopLoopSound();
	drop Delete();
}


spin()
{
	self endon( "death" );
	for ( ;; )
	{
		self RotateYaw( 360, 3 );
		wait 3;
	}
}


only_for( ent, player )
{
	players = get_players();
	for ( i = 0; i < players.size; i++ )
	{
		if ( players[i] == player )
		{
			ent SetVisibleToPlayer( players[i] );
		}
		else
		{
			ent SetInvisibleToPlayer( players[i] );
		}
	}
}


vulture_mist( player, origin )
{
	mists = GetEntArray( "bo2perks_mist", "targetname" );
	if ( mists.size >= 4 || !check_point_in_playable_area( origin ) )
	{
		return;
	}
	mist = Spawn( "script_model", origin + (0, 0, 8) );
	mist SetModel( "tag_origin" );
	mist.targetname = "bo2perks_mist";
	fx_on_tag( "bo2p_vulture_mist", mist, "tag_origin" );
	mist PlaySound( "vulture_mist_start" );
	mist PlayLoopSound( "vulture_mist_loop", 1 );
	LogPrint( "bo2perks: Vulture Aid stink cloud\n" );
	wait 15;
	mist StopLoopSound( 1 );
	mist PlaySound( "vulture_mist_stop" );
	play_fx( "bo2p_vulture_mist_end", mist.origin );
	mist.targetname = undefined;
	wait 1;
	mist Delete();
}


// in a stink cloud, zombies lose track of the Vulture Aid player (BO2)
vulture_mist_watch()
{
	self endon( "disconnect" );
	self endon( "bo2perks_lost_vulture" );
	inside = false;
	for ( ;; )
	{
		now = false;
		mists = GetEntArray( "bo2perks_mist", "targetname" );
		for ( i = 0; i < mists.size; i++ )
		{
			if ( DistanceSquared( mists[i].origin, self.origin ) < 72 * 72 )
			{
				now = true;
				break;
			}
		}
		if ( now != inside )
		{
			inside = now;
			self.ignoreme = inside;
			if ( inside )
			{
				self SetBlur( 1, 0.3 );
				self PlaySound( "vulture_mist_start" );
				if ( IsDefined( self.perk_hud[ "bo2perks_vulture" ] ) )
				{
					self.perk_hud[ "bo2perks_vulture" ] SetShader( "specialty_vulture_zombies_glow", 24, 24 );
				}
				LogPrint( "bo2perks: in the stink cloud, zombies ignore the player\n" );
			}
			else
			{
				self SetBlur( 0, 0.5 );
				if ( IsDefined( self.perk_hud[ "bo2perks_vulture" ] ) )
				{
					self.perk_hud[ "bo2perks_vulture" ] SetShader( "specialty_vulture_zombies", 24, 24 );
				}
			}
		}
		wait 0.25;
	}
}


// icons (effects) over the perk machines, the box, Pack-a-Punch and the wall weapons, seen by the Vulture Aid players only
vulture_icons_update()
{
	if ( !level.bo2perks_icon_fx.size )
	{
		return;
	}
	if ( !IsDefined( level.bo2perks_icons ) )
	{
		level.bo2perks_icons = [];
		targets = GetEntArray( "zombie_vending", "targetname" );
		for ( i = 0; i < targets.size; i++ )
		{
			if ( IsDefined( targets[i].script_noteworthy ) )
			{
				add_icon( targets[i].origin + (0, 0, 60), targets[i].script_noteworthy );
			}
		}
		keys = GetArrayKeys( level.bo2perks );
		for ( i = 0; i < keys.size; i++ )
		{
			if ( IsDefined( level.bo2perks[ keys[i] ].trigger ) )
			{
				add_icon( level.bo2perks[ keys[i] ].trigger.origin + (0, 0, 60), keys[i] );
			}
		}
		targets = GetEntArray( "zombie_vending_upgrade", "targetname" );
		for ( i = 0; i < targets.size; i++ )
		{
			add_icon( targets[i].origin + (0, 0, 60), "pap" );
		}
		targets = GetEntArray( "weapon_upgrade", "targetname" );
		for ( i = 0; i < targets.size; i++ )
		{
			add_icon( targets[i].origin + (0, 0, 20), "wall" );
		}
		level.bo2perks_box_icon = add_icon( (0, 0, -10000), "box" );
		level thread box_icon_follow();
		LogPrint( "bo2perks: Vulture Aid icons: " + level.bo2perks_icons.size + "\n" );
	}
	players = get_players();
	for ( i = 0; i < players.size; i++ )
	{
		for ( k = 0; k < level.bo2perks_icons.size; k++ )
		{
			if ( players[i] has_bo2perk( "vulture" ) )
			{
				level.bo2perks_icons[k] SetVisibleToPlayer( players[i] );
			}
			else
			{
				level.bo2perks_icons[k] SetInvisibleToPlayer( players[i] );
			}
		}
	}
}


add_icon( origin, key )
{
	if ( !IsDefined( level.bo2perks_icon_fx[ key ] ) )
	{
		return undefined;
	}
	icon = Spawn( "script_model", origin );
	icon SetModel( "tag_origin" );
	icon thread icon_fx_start( level.bo2perks_icon_fx[ key ] );
	level.bo2perks_icons[ level.bo2perks_icons.size ] = icon;
	return icon;
}


icon_fx_start( fx )
{
	wait_network_frame();
	PlayFXOnTag( fx, self, "tag_origin" );
}


box_icon_follow()
{
	for ( ;; )
	{
		if ( IsDefined( level.chests ) && IsDefined( level.chest_index ) && IsDefined( level.chests[ level.chest_index ] ) )
		{
			want = level.chests[ level.chest_index ].origin + (0, 0, 60);
			if ( DistanceSquared( want, level.bo2perks_box_icon.origin ) > 1 )
			{
				level.bo2perks_box_icon.origin = want;
			}
		}
		wait 1;
	}
}
