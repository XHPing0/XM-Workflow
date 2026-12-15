// Offline recognizer. Only accepts a bounded 16 kHz mono PCM stream on stdin.
// No microphone, shell, network, or arbitrary file-name arguments.
using System;
using System.IO;
using System.Speech.AudioFormat;
using System.Speech.Recognition;
using System.Globalization;
using System.Text;

internal static class XMSpeech
{
    static int Main()
    {
        try
        {
            RecognizerInfo best = null;
            foreach (RecognizerInfo r in SpeechRecognitionEngine.InstalledRecognizers())
            {
                if (best == null) best = r;
                if (r.Culture.Name == "zh-CN") { best = r; break; }
            }
            if (best == null) return 2;
            using (var audio = new MemoryStream())
            using (var input = Console.OpenStandardInput())
            using (var engine = new SpeechRecognitionEngine(best))
            {
                var data = new byte[8192];
                int length;
                while ((length = input.Read(data, 0, data.Length)) > 0)
                {
                    if (audio.Length + length > 32000*65) return 3;
                    audio.Write(data, 0, length);
                }
                if (audio.Length == 0 || (audio.Length & 1) != 0) return 3;
                audio.Position = 0;
                engine.LoadGrammar(new DictationGrammar());
                engine.InitialSilenceTimeout = TimeSpan.FromSeconds(64);
                engine.SetInputToAudioStream(audio, new SpeechAudioFormatInfo(
                    16000, AudioBitsPerSample.Sixteen, AudioChannel.Mono));
                using (var done = new System.Threading.ManualResetEvent(false))
                {
                    bool failed = false;
                    engine.SpeechRecognized += delegate(object sender, SpeechRecognizedEventArgs args)
                    {
                        var result = args.Result;
                        if (String.IsNullOrWhiteSpace(result.Text) || result.Audio == null) return;
                        var start = result.Audio.AudioPosition.TotalMilliseconds;
                        var end = start + result.Audio.Duration.TotalMilliseconds;
                        Console.WriteLine(String.Format(CultureInfo.InvariantCulture, "{0:F3}\t{1:F3}\t{2:F4}\t{3}",
                            start, end, result.Confidence, Convert.ToBase64String(Encoding.UTF8.GetBytes(result.Text))));
                    };
                    engine.RecognizeCompleted += delegate(object sender, RecognizeCompletedEventArgs args)
                    {
                        failed = args.Error != null;
                        done.Set();
                    };
                    engine.RecognizeAsync(RecognizeMode.Multiple);
                    if (!done.WaitOne(TimeSpan.FromSeconds(90))) return 5;
                    if (failed) return 4;
                }
            }
            return 0;
        }
        catch (Exception exc)
        {
            Console.Error.WriteLine(exc.GetType().Name);
            return 4;
        }
    }
}
