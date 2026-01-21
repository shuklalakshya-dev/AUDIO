import torchaudio
import torch
import os
import shutil

# Compatibility fix for torchaudio >= 2.1
# Must be applied BEFORE importing speechbrain
if not hasattr(torchaudio, "list_audio_backends"):
    def _list_audio_backends():
        return ["soundfile"]
    torchaudio.list_audio_backends = _list_audio_backends
    # Also patch get_audio_backend if missing
    if not hasattr(torchaudio, "get_audio_backend"):
        torchaudio.get_audio_backend = lambda: "soundfile"

# Windows Permission Fix: Force copy instead of symlink
if os.name == 'nt':
    def symlink_force_copy(src, dst, target_is_directory=False):
        try:
            # Ensure parent directory exists
            parent_dir = os.path.dirname(dst)
            if not os.path.exists(parent_dir):
                os.makedirs(parent_dir, exist_ok=True)

            # Avoid self-copy error
            if os.path.abspath(src) == os.path.abspath(dst):
                return

            # Remove existing destination
            if os.path.exists(dst):
                if os.path.isdir(dst):
                    shutil.rmtree(dst)
                else:
                    os.remove(dst)
            
            print(f"Copying model file (fixing permissions): {src} -> {dst}")
            if os.path.isdir(src):
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)
        except Exception as e:
            print(f"CRITICAL ERROR copying model file: {e}")
            # Re-raise to ensure we know if it failed
            raise e

    os.symlink = symlink_force_copy
    print("Patched os.symlink to use copy for Windows compatibility.")

from speechbrain.inference.classifiers import EncoderClassifier
from collections import Counter
import concurrent.futures


class LanguageDetector:
    def __init__(self):
        # Load model (will download on first run)
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Loading SpeechBrain model on {self.device}...")
        self.classifier = EncoderClassifier.from_hparams(
            source="speechbrain/lang-id-voxlingua107-ecapa",
            savedir="tmp_model",
            run_opts={"device": self.device}
        )
        print("Model loaded.")

    def detect(self, file_path):
        # segment_duration is now internal optimized param
        segment_duration = 6.0
        try:
            import soundfile as sf
            data, fs = sf.read(file_path)
            signal = torch.from_numpy(data).float()
            if len(signal.shape) == 1:
                signal = signal.unsqueeze(0)
            elif signal.shape[0] > signal.shape[1]:
                signal = signal.transpose(0, 1)
        except Exception as e:
            print(f"Soundfile load failed: {e}")
            signal, fs = torchaudio.load(file_path)
        
        # Resample to 16k
        if fs != 16000:
            resampler = torchaudio.transforms.Resample(fs, 16000).to(self.device)
            signal = signal.to(self.device)
            signal = resampler(signal)
            fs = 16000
        else:
            signal = signal.to(self.device)
        if signal.dim() > 1:
            signal = signal[0]

        # 0. Peak Normalization
        # Ensure consistent volume levels for silence detection and model stability
        if torch.abs(signal).max() > 0:
            signal = signal / torch.abs(signal).max()

        # 1. Silence/Energy Filtering
        global_rms = torch.sqrt(torch.mean(signal**2))
        silence_thresh = global_rms * 0.05 # Lower threshold to keep quiet speech

        # Ultra-Fast Segmentation
        # 6.0s is closer to ECAPA-TDNN training conditions than 10s
        chunk_length = int(6.0 * fs) 
        stride = int(chunk_length * 0.5)
        
        if signal.shape[0] < chunk_length:
            padding = torch.zeros(chunk_length - signal.shape[0], device=self.device)
            signal = torch.cat([signal, padding])
            windows = signal.unsqueeze(0)
        else:
            windows = signal.unfold(0, chunk_length, stride)

        batch_size = 32 # Keep it fast
        
        aggregated_probs = None
        valid_chunks_count = 0
        
        n_windows = windows.shape[0]
        
        for i in range(0, n_windows, batch_size):
            batch = windows[i:i+batch_size]
            
            # Silence Filter
            rms = torch.sqrt(torch.mean(batch**2, dim=1))
            active_mask = rms > silence_thresh
            
            if not active_mask.any():
                continue
                
            active_batch = batch[active_mask]
            
            # Inference
            # Returns: (log_probs, score, index, text_lab)
            predictions = self.classifier.classify_batch(active_batch)
            log_probs = predictions[0] 
            
            # CRITICAL FIX: Always convert LogSoftmax to Linear Probabilities
            # Summing LogProbs = Product of Probs (Geometric Mean) -> Very sensitive to outliers/zeros.
            # Summing Linear Probs = Arithmetic Mean -> Robust voting.
            linear_probs = torch.exp(log_probs)

            # Accumulate
            if aggregated_probs is None:
                aggregated_probs = torch.sum(linear_probs, dim=0)
            else:
                aggregated_probs += torch.sum(linear_probs, dim=0)
                
            valid_chunks_count += active_batch.shape[0]

        return self._decode_probabilities(aggregated_probs, valid_chunks_count)

    def _decode_probabilities(self, aggregated_probs, count):
        if aggregated_probs is None or count == 0:
             return {"primary_language": "Unknown/Silence", "confidence": 0.0, "secondary_languages": {}}
             
        # Normalize to get average probability
        avg_probs = aggregated_probs / count
        
        # User requested ONLY one result ("the right and major language")
        # Get top 1 index only
        top_val, top_ind = torch.topk(avg_probs, k=1)
        
        # Decode
        label = self.classifier.hparams.label_encoder.decode_torch(top_ind)[0]
        confidence = top_val.item()
             
        return {
           "primary_language": label,
           "confidence": round(confidence * 100, 2),
           "secondary_languages": {} # Explicitly empty as per user request
        }
             
        # Exception handling removed for cleaner flow, standard SB shouldn't fail here.
        # If it does, 500 error is appropriate.

    # Remove old aggregation methods
    def _aggregate_weighted(self, results):
         pass
    def _aggregate(self, results):
         pass
    def _predict_chunk(self, w): 
         pass

    def _aggregate_weighted(self, results):
        if not results:
            return {"primary_language": "Unknown or Silence", "confidence": 0.0, "secondary_languages": {}}
            
        # Weighted voting: Sum scores for each language
        lang_scores = Counter()
        total_score_sum = 0.0
        
        for lang, score in results:
            # Boost score slightly to reward consistency? No, simple sum is good.
            lang_scores[lang] += score
            total_score_sum += score
            
        if total_score_sum == 0:
             return {"primary_language": "Unknown", "confidence": 0.0, "secondary_languages": {}}

        # normalize
        final_scores = {lang: score/total_score_sum for lang, score in lang_scores.items()}
        
        # Sort
        sorted_langs = sorted(final_scores.items(), key=lambda x: x[1], reverse=True)
        primary_lang, primary_conf = sorted_langs[0]
        
        # Filter secondary: only include if > 1%
        secondary = {l: s for l, s in sorted_langs if s > 0.01}
        
        return {
            "primary_language": primary_lang,
            "confidence": round(primary_conf * 100, 2),
            "secondary_languages": secondary
        }
# Global instance
detector = None

def get_detector():
    global detector
    if detector is None:
        detector = LanguageDetector()
    return detector
