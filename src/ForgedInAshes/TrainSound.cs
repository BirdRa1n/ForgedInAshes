// Locomotive sounds (client side): TrainView adds this to every locomotive model and steps it each frame.
//
//   * exhaust beats: one chuff (fe_train_chuff_1..6, cut from a public-domain recording, Art/feSounds/CREDITS.md)
//     every quarter turn of the driving wheels (2 x pi x 0.70 m / 4 = 1.10 m run), so the beat follows the wheels
//     and the rods; only while steam is on (throttle or autopilot driving), louder while it pulls away;
//   * wheels on the rail (fe_train_roll_lp), pitch and volume with speed;
//   * brake squeal (fe_train_brake_lp) while braking above walking speed;
//   * a standing engine (fe_train_idle_lp: simmer and the air pump), quieter on the move;
//   * whistle: the driver's horn key (the vehicles' HonkHorn, X by default) gives the long blast
//     (fe_train_whistle); the autopilot gives two short toots (fe_train_toot) when it pulls out of a station.
// The AudioSources are instances of the game's vehicle source (@:Sounds/Prefabs/AudioSource_Vehicle.prefab, the
// motorbike's) so they go through the game's mixer (volume options) and fall off with distance like a vehicle;
// the clips come from the mod bundle (FeBuild puts every Art/feSounds/*.wav in it). Paused with the game.
// C# 5 only.

using System.Collections.Generic;
using UnityEngine;

namespace ForgedInAshes
{
    public class TrainSound : MonoBehaviour
    {
        const string Bundle = "#@modfolder(ForgedInAshes):Resources/forgedinashes.unity3d?";
        const string SourcePrefab = "@:Sounds/Prefabs/AudioSource_Vehicle.prefab";
        const float BeatRun = 2f * Mathf.PI * 0.70f / 4f;     // metres per exhaust beat (driver radius 0.70 m)

        static readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>();
        static GameObject sourcePrefab;
        static bool prefabTried;

        AudioSource idle, roll, brake, beat, horn;
        AudioClip[] chuffs;
        bool ready, paused, hasLast, wasMoving;
        Vector3 last;
        float run, lastV, accel, tootAt = -1f;
        int tootLeft, chuffIx;

        static AudioClip Clip(string name)
        {
            AudioClip c;
            if (clips.TryGetValue(name, out c)) return c;
            c = null;
            try { c = DataLoader.LoadAsset<AudioClip>(Bundle + name, false); }
            catch (System.Exception) { c = null; }
            if (c == null) Log.Warning(ForgedInAshesMod.LogPrefix + "train sound: clip " + name + " not in the bundle");
            clips[name] = c;
            return c;
        }

        AudioSource Source(string name, Vector3 local, bool loop)
        {
            if (!prefabTried)
            {
                prefabTried = true;
                try { sourcePrefab = DataLoader.LoadAsset<GameObject>(SourcePrefab, false); }
                catch (System.Exception) { sourcePrefab = null; }
                if (sourcePrefab == null) Log.Warning(ForgedInAshesMod.LogPrefix + "train sound: no " + SourcePrefab + ", plain AudioSource");
            }
            GameObject go = sourcePrefab != null ? Object.Instantiate(sourcePrefab) : new GameObject();
            go.name = "FeTrainSound_" + name;
            go.transform.SetParent(transform, false);
            go.transform.localPosition = local;
            AudioSource s = go.GetComponent<AudioSource>();
            if (s == null)
            {
                s = go.AddComponent<AudioSource>();
                s.spatialBlend = 1f;
                s.rolloffMode = AudioRolloffMode.Linear;
                s.minDistance = 4f;
                s.maxDistance = 60f;
            }
            s.playOnAwake = false;
            s.loop = loop;
            s.clip = loop ? Clip(name) : null;
            s.volume = 0f;
            s.dopplerLevel = 0.6f;
            if (s.maxDistance < 50f) s.maxDistance = 50f;
            return s;
        }

        void Setup()
        {
            ready = true;
            // car space: +z forward, y up from the rail top (front of the 8 m locomotive at z = +4)
            idle = Source("fe_train_idle_lp", new Vector3(0f, 1.8f, 0.5f), true);
            roll = Source("fe_train_roll_lp", new Vector3(0f, 0.5f, 0f), true);
            brake = Source("fe_train_brake_lp", new Vector3(0f, 0.6f, 0f), true);
            beat = Source("fe_train_chuff", new Vector3(0f, 3.0f, 2.8f), false);      // the chimney
            horn = Source("fe_train_whistle", new Vector3(0.35f, 3.9f, -1.42f), false); // the whistle on the cab roof
            horn.maxDistance = Mathf.Max(horn.maxDistance, 120f);
            chuffs = new AudioClip[6];
            for (int i = 0; i < chuffs.Length; i++) chuffs[i] = Clip("fe_train_chuff_" + (i + 1));
            foreach (AudioSource s in new AudioSource[] { idle, roll, brake })
                if (s != null && s.clip != null) { s.time = Random.Range(0f, s.clip.length * 0.9f); s.Play(); }
        }

        /// <summary>Long blast (the driver's horn key) or two short toots.</summary>
        public void Whistle(bool longBlast)
        {
            if (!ready) Setup();
            if (horn == null) return;
            if (longBlast)
            {
                AudioClip c = Clip("fe_train_whistle");
                if (c == null) return;
                if (horn.isPlaying && horn.clip == c && horn.time < c.length * 0.6f) return;  // already sounding
                horn.clip = c;
                horn.volume = 1f;
                horn.pitch = 1f;
                horn.Play();
            }
            else
            {
                tootLeft = 2;
                tootAt = Time.time;
            }
        }

        /// <summary>pos / rot: the car in absolute world space. Steam is on while the driver opens the throttle (and
        /// does not brake) or the autopilot drives; braking = the brake, a strong slowdown or reversing against the
        /// motion.</summary>
        public void Step(Train t, Vector3 pos, Quaternion rot)
        {
            if (!ready) Setup();
            GameManager gm = GameManager.Instance;
            bool pause = gm != null && gm.IsPaused();
            if (pause != paused)
            {
                paused = pause;
                foreach (AudioSource s in new AudioSource[] { idle, roll, brake, beat, horn })
                {
                    if (s == null) continue;
                    if (pause) s.Pause();
                    else s.UnPause();
                }
            }
            if (pause) return;
            float dt = Mathf.Max(Time.deltaTime, 0.001f);
            float ds = 0f;
            if (hasLast)
            {
                Vector3 d = pos - last;
                if (d.sqrMagnitude < 400f) ds = Vector3.Dot(d, rot * Vector3.forward);
            }
            last = pos;
            hasLast = true;
            float v = Mathf.Abs(t.V);
            accel = Mathf.Lerp(accel, (v - lastV) / dt, Mathf.Clamp01(dt * 4f));
            lastV = v;
            bool steam = t.Fuel > 0f && (t.Manual ? Mathf.Abs(t.Throttle) > 0.01f && !t.Brake && t.Throttle * t.V >= -0.05f
                                                  : t.Run && accel > -0.2f);
            bool braking = v > 0.8f && (t.Brake || accel < -0.4f || (t.Manual && t.Throttle * t.V < -0.05f));

            // exhaust beats with the wheels
            if (steam && chuffs != null && beat != null)
            {
                run += Mathf.Abs(ds);
                if (run > BeatRun * 3f) run = BeatRun;                                 // a jump (teleport, reload)
                float rate = v / BeatRun;                                              // beats per second
                if (run >= BeatRun)
                {
                    run -= BeatRun;
                    AudioClip c = chuffs[chuffIx];
                    chuffIx = (chuffIx + 1 + Random.Range(0, 2)) % chuffs.Length;
                    if (c != null)
                    {
                        float work = Mathf.Clamp01(0.55f + accel * 0.6f);                // louder while it pulls
                        float blur = Mathf.Clamp01(7f / Mathf.Max(rate, 0.1f));           // fast beats run together
                        beat.pitch = Mathf.Clamp(0.86f + v * 0.018f, 0.8f, 1.15f) * Random.Range(0.96f, 1.04f);
                        beat.PlayOneShot(c, Mathf.Lerp(0.45f, 1f, work) * Mathf.Lerp(0.55f, 1f, blur));
                    }
                }
            }
            else run = Mathf.Min(run, BeatRun * 0.5f);                                // the first beat comes soon on starting

            Fade(roll, Mathf.Clamp01(v / 7f) * 0.85f, dt, 2f);
            if (roll != null) roll.pitch = Mathf.Clamp(0.55f + v * 0.07f, 0.55f, 1.6f);
            Fade(brake, braking ? Mathf.Clamp01(v / 8f) * 0.55f : 0f, dt, braking ? 3f : 5f);
            if (brake != null) brake.pitch = Mathf.Clamp(0.85f + v * 0.02f, 0.85f, 1.15f);
            Fade(idle, v < 0.3f ? 0.45f : 0.22f, dt, 1f);

            // the autopilot toots twice when it pulls out
            bool moving = v > 0.3f;
            if (moving && !wasMoving && t.Run && !t.Manual) Whistle(false);
            wasMoving = moving;
            if (tootLeft > 0 && Time.time >= tootAt && horn != null)
            {
                AudioClip c = Clip("fe_train_toot");
                if (c != null) horn.PlayOneShot(c, 0.9f);
                tootLeft--;
                tootAt = Time.time + 0.75f;
            }
        }

        static void Fade(AudioSource s, float target, float dt, float speed)
        {
            if (s == null || s.clip == null) return;
            s.volume = Mathf.MoveTowards(s.volume, target, dt * speed);
            if (s.volume > 0.001f && !s.isPlaying) s.Play();
        }
    }
}
