#include maps\_utility;
#include common_scripts\utility;
#include maps\_zombiemode_utility;

// HELLHOUNDS MOD - not part of the original game. Ascension: hellhound rounds replace the space monkey rounds.
//
// Retail Ascension (maps\zombie_cosmodrome.gsc main) never inits dogs: level.custom_ai_type holds only the monkey init,
// whose monkey_round_tracker (_zombiemode_ai_monkey.gsc:1056) waits for power + a bought perk, then turns a round into a
// monkey round every 4-5 rounds. The map already has what the retail dog code needs except the dog itself:
// - level.dog_spawn_func = dog_spawn_factory_logic (zombie_cosmodrome.gsc), and every zone has its "<zone>_dog" spawn
//   structs (50 of them), which the zone manager puts in level.enemy_dog_locations (_zombiemode_zone_manager.gsc:201,686);
// - the dog anims (common_zombie), the dog round music and the dog gib effect.
// The dog actor (aitype zombie_dog, model zombie_wolf), its lightning/eye/trail effects and its sounds come from Kino's
// zone (+set bo1_mod_zones zombie_theater) and the spawner from maps\zombie_cosmodrome.zombie_theater.ents (Kino's
// zombie_spawner_dog_init, parked on Ascension's centrifuge dog spot).
//
// This runs from that zone's hook, after the level main: the retail dog init (_zombiemode_ai_dogs.gsc init, what Kino's
// level.custom_ai_type runs) and Kino's enable_dog_rounds (zombie_theater.gsc:88): first dog round 5-7, then every 4-5
// rounds, dog health 400/900/1300/1600, max ammo at the last dog. The monkey round never comes: its next round is kept out
// of reach. Without the dog spawner (zone not loaded) nothing changes and the monkeys stay.
//
// Dvars (cmdline.txt, optional): vita_hellhounds_first N - the first dog round is round N (testing); vita_hellhounds_log 1 -
// round events in ux0:data/bo1zombies/main/games_mp.log.

main()
{
	if ( IsDefined( level.hellhounds_done ) )
		return;
	level.hellhounds_done = true;
	if ( Tolower( GetDvar( #"mapname" ) ) != "zombie_cosmodrome" )
		return;
	spawners = GetEntArray( "zombie_spawner_dog_init", "targetname" );
	if ( spawners.size == 0 )
	{
		LogPrint( "hellhounds: no zombie_spawner_dog_init (needs +set bo1_mod_zones zombie_theater), monkeys stay\n" );
		return;
	}
	maps\_zombiemode_ai_dogs::init();
	maps\_zombiemode_ai_dogs::enable_dog_rounds();
	first = GetDvarInt( #"vita_hellhounds_first" );
	if ( first > 0 )
		level.next_dog_round = first;
	log( "dogs on, spawners " + level.enemy_dog_spawns.size + ", first dog round " + level.next_dog_round );
	level thread no_monkey_rounds();
	level thread round_log();
}


log( msg )
{
	if ( GetDvarInt( #"vita_hellhounds_log" ) )
		LogPrint( "hellhounds: " + msg + "\n" );
}


// monkey_round_tracker sets level.next_monkey_round once power is on and a perk is bought (round + 1..3), then only moves
// it on in a monkey round; kept far ahead, that round never comes (the tracker compares on "between_round_over")
no_monkey_rounds()
{
	level endon( "end_game" );
	for ( ;; )
	{
		if ( IsDefined( level.next_monkey_round ) && level.next_monkey_round < 1000000 )
		{
			level.next_monkey_round = 1000000;
			log( "monkey rounds off" );
		}
		wait 0.05;
	}
}


round_log()
{
	level endon( "end_game" );
	for ( ;; )
	{
		level waittill( "between_round_over" );
		wait 0.05;
		log( "round " + level.round_number + " dog_round " + flag( "dog_round" ) + " next dog round " + level.next_dog_round + " dog locations " + level.enemy_dog_locations.size );
	}
}
