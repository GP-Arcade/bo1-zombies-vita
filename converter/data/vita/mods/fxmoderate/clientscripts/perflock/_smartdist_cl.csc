#include clientscripts\_utility;

// SMART DRAW DISTANCE, client side - not part of the original game (identical copy in every mod that ships it).
// With a render distance (r_zfar) the Vita port fades the world into the map's fog colour toward it (r_vita_distfog).
// Kino der Toten's fog colour is a light grey (createart: 0.64) but its fog is so thin that the Vita never draws it
// (r_vita_fog 2): the grey only shows where the render distance cuts the far walls of the foyer, as light holes.
// smartdist_fade 1 (default) gives Kino a dark fog colour with the same distances, so the cut fades into the dark of the
// theatre instead. The dog rounds' own fog (zombie_theater_fx.csc dog_start_monitor) is left as it is; at their end
// (dog_stop) the dark colour is put back.

init()
{
	if ( !GetDvarInt( #"smartdist" ) )
	{
		return;
	}
	map = GetDvar( #"mapname" );
	if ( map == "zombie_theater" && GetDvar( #"smartdist_fade" ) != "0" )
	{
		level thread kino_fade();
	}
}


kino_fade()
{
	level thread kino_fade_after_dogs();
	wait( 1 );		// after the map's own dog_stop at its start
	level.smartdist_pct = -1;
	while ( true )
	{
		// smartdist_fade_pct can be changed during the game (tests: 64 = the map's own grey)
		if ( kino_pct() != level.smartdist_pct && !IsDefined( level.smartdist_dogs ) )
		{
			kino_fog( 0 );
		}
		wait( 0.5 );
	}
}


kino_pct()
{
	c = GetDvarInt( #"smartdist_fade_pct" );
	if ( c <= 0 )
	{
		c = 8;
	}
	return c;
}


kino_fade_after_dogs()
{
	while ( true )
	{
		level waittill( "dog_start" );
		level.smartdist_dogs = true;
		level waittill( "dog_stop" );
		wait( 0.1 );
		level.smartdist_dogs = undefined;
		kino_fog( 7 );
	}
}


// zombie_theater_fx.csc dog_stop_monitor's fog with a dark colour
kino_fog( time )
{
	c = kino_pct();		// fog colour in percent (default 8; the map's own is 64)
	level.smartdist_pct = c;
	f = c / 100.0;
	setVolFog( 155.625, 2332.79, 677.241, 23.2733, f, f, f, 1, 0.243137, 0.270588, 0.270588, 0.291692, -0.720765, 0.628819, 0, 0, time, 1 );
	SetDvar( "smartdist_fade_status", "kino fog colour " + f );
	PrintLn( "smartdist: kino fog colour " + f );
}
