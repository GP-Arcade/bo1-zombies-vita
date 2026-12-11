#include maps\_utility;
#include common_scripts\utility;
#include maps\_zombiemode_utility;

register()
{
	maps\_modstack::add( "_zombiemode_ffotd::main_end", ::main_end );
}

main_end()
{
	level thread run();
}

run()
{
	flag_wait( "all_players_connected" );
	wait 8;
	p = get_players()[0];
	p EnableInvulnerability();
	list = StrTok( GetDvar( #"camo_gun_list" ), "," );
	for ( i = 0; i < list.size; i++ )
	{
		p GiveWeapon( list[i] );
		p GiveMaxAmmo( list[i] );
		p SwitchToWeapon( list[i] );
		LogPrint( "CAMOTEST gave " + list[i] + " t " + GetTime() + "\n" );
		for ( k = 0; k < 40; k++ ) LogPrint( "padpadpadpadpadpadpadpadpadpadpadpadpad\n" );
		wait 16;
	}
	LogPrint( "CAMOTEST done\n" );
}
