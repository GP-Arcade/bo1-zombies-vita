#include maps\_utility;
#include common_scripts\utility;
#include maps\_zombiemode_utility;

// RANDOM CAMO - not part of the original game.
// The engine's weapon camo is picked by the camo index inside a weapon's "options" (CalcWeaponOptions( camo, lens,
// reticle, reticle color ), the same call Pack-a-Punch uses with camo 15). This mod's mod.ff registers the camo
// images the Vita data lacks, so indexes 1..14 show the textures in this mod's images iwd.
// Each new game one camo is drawn from the pool; every player's guns get it (UpdateWeaponOptions), also guns that
// are bought or boxed later. Pack-a-Punched guns keep their own look.
// Dvars: camo_mode 0 = one camo for the whole game (default), 1 = a different random camo per gun
//        camo_pool  "1,2,3,..." camo indexes to draw from (default 1..14)
//        camo_force N  always camo N (test); camo_upgraded 1 = also camo the upgraded guns (default 0)
main_end()
{
	level thread run();
}

run()
{
	flag_wait( "all_players_connected" );
	pool = [];
	s = GetDvar( #"camo_pool" );
	if ( s == "" )
	{
		for ( i = 1; i <= 14; i++ ) pool[pool.size] = i;
	}
	else
	{
		t = StrTok( s, "," );
		for ( i = 0; i < t.size; i++ ) pool[pool.size] = Int( t[i] );
	}
	level.camo_game = pool[RandomInt( pool.size )];
	if ( GetDvarInt( #"camo_force" ) > 0 ) level.camo_game = GetDvarInt( #"camo_force" );
	LogPrint( "RANDOM CAMO: this game's camo " + level.camo_game + "\n" );
	level.camo_pool = pool;
	players = get_players();
	for ( i = 0; i < players.size; i++ ) players[i] thread watch();
	level thread on_connect();
}

on_connect()
{
	for ( ;; )
	{
		level waittill( "connected", p );
		p thread watch();
	}
}

watch()
{
	self endon( "disconnect" );
	self.camo_applied = [];
	for ( ;; )
	{
		w = self GetWeaponsListPrimaries();
		for ( i = 0; i < w.size; i++ )
		{
			if ( !self HasWeapon( w[i] ) ) continue;
			if ( !GetDvarInt( #"camo_upgraded" ) && maps\_zombiemode_weapons::is_weapon_upgraded( w[i] ) ) continue;
			if ( IsDefined( self.camo_applied[w[i]] ) ) continue;
			c = level.camo_game;
			if ( GetDvarInt( #"camo_mode" ) == 1 && GetDvarInt( #"camo_force" ) == 0 ) c = level.camo_pool[RandomInt( level.camo_pool.size )];
			self UpdateWeaponOptions( w[i], self CalcWeaponOptions( c, 0, 0, 0 ) );
			self.camo_applied[w[i]] = c;
			LogPrint( "RANDOM CAMO: " + w[i] + " camo " + c + "\n" );
		}
		// a gun that was taken (replaced by a box gun) and comes back must be camo'd again
		keys = GetArrayKeys( self.camo_applied );
		for ( i = 0; i < keys.size; i++ )
		{
			if ( !self HasWeapon( keys[i] ) ) self.camo_applied[keys[i]] = undefined;
		}
		wait 1;
	}
}
