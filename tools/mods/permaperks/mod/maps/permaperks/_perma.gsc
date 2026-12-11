// PERMANENT PERKS - not part of the original game. Widow's Wine, Vulture Aid and Electric Cherry on every map, from the
// start of the game for every player, never lost (not on going down, not on bleeding out and coming back). There are no
// machines to buy them from. They are this script's own (no engine specialty: SetPerk would also switch on a multiplayer
// perk's effect): player.bo2perks[ name ]. They do not count toward the 4-perk limit (player.num_perks is not touched,
// so the game's own perks still have all four places) and the machines of the game (Mule Kick, Deadshot ...) stay as they
// are. The HUD icons, effects and sounds come from this mod's mod.ff: the user's own converted Nuketown Zombies custom map
// zone, cut down by tools/mods/slim_mod_zone.py to these assets (nothing in it replaces one of the game's own).
// Behaviour follows Black Ops II / III:
//   Electric Cherry: reloading sends out an electric blast - the emptier the magazine, the bigger (32 to 128 units,
//     up to 1045 damage); reloads in quick succession hit fewer zombies (all, 8, 4, 2, then none until 3 s after a
//     reload). Going down sets off a big blast (500 units, 1000 damage, up to 10 zombies).
//   Vulture Aid: icons over the perk machines, the mystery box, Pack-a-Punch and the wall weapons; zombies may drop
//     (20%) points (10 / 20), some ammo for the gun in hand (a tenth of a magazine) or a green stink cloud - standing
//     in it, zombies lose track of you. Drops are seen and picked up only by the player; max 10 at once.
//   Widow's Wine: a zombie's melee hit on you sets off a web burst (every 5 s at most): zombies within 175 units are
//     webbed for 16 s (half speed, walking) and take a little damage; your frag grenades do the same where they land
//     (the grenade itself still explodes as always); webbed zombies pay points while webbed (BO3: the Nuketown map's
//     own script, which this one follows).
// Log: games_mp.log lines "permaperks: ...".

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
	add_perk( "cherry", "Electric Cherry", "specialty_cherry_zombies" );
	add_perk( "vulture", "Vulture Aid", "specialty_vulture_zombies" );
	add_perk( "widows", "Widow's Wine", "specialty_widowswine_zombies" );

	PrecacheModel( "bo2_p6_zm_perk_vulture_points" );
	PrecacheModel( "bo2_p6_zm_perk_vulture_ammo" );
	PrecacheModel( "tag_origin" );
	PrecacheShader( "specialty_vulture_zombies_glow" );

	// effects: Electric Cherry 5, Vulture Aid 3 + 13 icons, Widow's Wine 2. A map near the engine's limit of effects
	// (G_FindConfigstringIndex overflow: a fatal error at load; Shangri-La, measured in Vita3K) gets one shock for every
	// Electric Cherry blast, the drops' glow, the stink cloud and the 2 web effects, and no icons.
	// dvar permaperks_fx: 2 full, 1 those, 0 none
	fx = 2;
	if ( is_fx_tight_map() )
	{
		fx = 1;
	}
	if ( GetDvar( #"permaperks_fx" ) != "" )
	{
		fx = GetDvarInt( #"permaperks_fx" );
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
	// Vulture Aid's icons are 13 more effects: a map near the engine's effects limit goes without them
	// dvar permaperks_icons 0 / 1 overrides
	level.bo2perks_icon_fx = [];
	icons = fx >= 2;
	if ( GetDvar( #"permaperks_icons" ) != "" )
	{
		icons = GetDvarInt( #"permaperks_icons" ) != 0;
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
		icon_fx( "specialty_additionalprimaryweapon", "vulture/fx_vulture_mule" );
		icon_fx( "specialty_deadshot", "vulture/fx_vulture_deadshot" );
	}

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
	level thread on_player_connect();
}


add_perk( name, title, shader )
{
	p = SpawnStruct();
	p.name = name;
	p.title = title;
	p.shader = shader;
	level.bo2perks[ name ] = p;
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


on_player_connect()
{
	// players already in the game when this starts, and those who join later
	players = get_players();
	for ( i = 0; i < players.size; i++ )
	{
		players[i] thread player_setup();
	}
	for ( ;; )
	{
		level waittill( "connected", player );
		player thread player_setup();
	}
}


// the perks are on from the first spawn; coming back after bleeding out / a new spawn puts the icons back
player_setup()
{
	self endon( "disconnect" );
	self.bo2perks = [];
	for ( ;; )
	{
		if ( IsAlive( self ) )
		{
			self give_bo2perks();
		}
		self waittill( "spawned_player" );
		wait 0.5;
	}
}


has_bo2perk( name )
{
	return IsDefined( self.bo2perks ) && is_true( self.bo2perks[ name ] );
}


give_bo2perks()
{
	self notify( "bo2perks_reset" );
	if ( !IsDefined( self.bo2perks_hud ) )
	{
		self.bo2perks_hud = [];
	}
	keys = GetArrayKeys( self.bo2perks_hud );
	for ( i = 0; i < keys.size; i++ )
	{
		self.bo2perks_hud[ keys[i] ] destroy_hud();
	}
	self.bo2perks_hud = [];
	self.bo2perks = [];
	order = [];
	order[0] = "widows";
	order[1] = "vulture";
	order[2] = "cherry";
	for ( i = 0; i < order.size; i++ )
	{
		name = order[i];
		p = level.bo2perks[ name ];
		self.bo2perks[ name ] = true;
		// HUD: a second row above the game's perk row (maps\_zombiemode_perks.gsc perk_hud_create), so the game's four
		// perks keep their row
		hud = create_simple_hud( self );
		hud.foreground = true;
		hud.sort = 1;
		hud.hidewheninmenu = false;
		hud.alignX = "left";
		hud.alignY = "bottom";
		hud.horzAlign = "user_left";
		hud.vertAlign = "user_bottom";
		hud.x = 12 + i * 30;
		hud.y = hud.y - 100;
		hud.alpha = 1;
		hud SetShader( p.shader, 24, 24 );
		self.bo2perks_hud[ name ] = hud;
	}
	LogPrint( "permaperks: " + self.playername + " has Widow's Wine, Vulture Aid and Electric Cherry\n" );
	self thread cherry_reloads();
	self thread cherry_last_stand();
	self thread vulture_mist_watch();
	self thread widows_melee();
	self thread widows_grenades();
	level thread vulture_icons_update();
}


// ---- Electric Cherry: the blast on going down

cherry_last_stand()
{
	self endon( "disconnect" );
	self endon( "bo2perks_reset" );
	for ( ;; )
	{
		self waittill( "player_downed" );
		self thread cherry_blast( 1, 500, 1000, 10, "bo2p_cherry_large" );
		LogPrint( "permaperks: Electric Cherry last-stand blast\n" );
	}
}


// ---- Widow's Wine (follows the Nuketown Zombies map's own script, here without the grenade weapon / machine)

// a zombie's melee hit on the player: "damage" with MOD_MELEE
widows_melee()
{
	self endon( "disconnect" );
	self endon( "bo2perks_reset" );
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
		LogPrint( "permaperks: Widow's Wine web burst (melee)\n" );
		self thread widows_burst( self.origin, 175 );
	}
}


// the player's frag grenades: webbed where it lands (the grenade is left alone and explodes as always)
widows_grenades()
{
	self endon( "disconnect" );
	self endon( "bo2perks_reset" );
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
	LogPrint( "permaperks: Widow's Wine web burst (grenade)\n" );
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
	LogPrint( "permaperks: web burst webbed " + webbed + "\n" );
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
	self endon( "bo2perks_reset" );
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
	LogPrint( "permaperks: Electric Cherry blast radius " + int( radius ) + " damage " + damage + " hit " + hit + " killed " + killed + "\n" );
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
	LogPrint( "permaperks: Vulture Aid drop " + type + "\n" );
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
			LogPrint( "permaperks: Vulture Aid +" + points + " points\n" );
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
			LogPrint( "permaperks: Vulture Aid +" + add + " ammo for " + weapon + "\n" );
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
	LogPrint( "permaperks: Vulture Aid stink cloud\n" );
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
	self endon( "bo2perks_reset" );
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
				if ( IsDefined( self.bo2perks_hud[ "vulture" ] ) )
				{
					self.bo2perks_hud[ "vulture" ] SetShader( "specialty_vulture_zombies_glow", 24, 24 );
				}
				LogPrint( "permaperks: in the stink cloud, zombies ignore the player\n" );
			}
			else
			{
				self SetBlur( 0, 0.5 );
				if ( IsDefined( self.bo2perks_hud[ "vulture" ] ) )
				{
					self.bo2perks_hud[ "vulture" ] SetShader( "specialty_vulture_zombies", 24, 24 );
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
		LogPrint( "permaperks: Vulture Aid icons: " + level.bo2perks_icons.size + "\n" );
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
