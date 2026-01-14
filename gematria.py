#!/usr/bin/env python3

import argparse
import sys
import collections
import re
import random


# Cipher Definitions
SUPPORTED_CIPHERS = ["simple", "english", "jewish"]

def get_cipher_map(cipher_name):
    cipher_name = cipher_name.lower()
    mapping = {}

    if cipher_name == "simple":
        for i, char in enumerate("abcdefghijklmnopqrstuvwxyz"):
            mapping[char] = i + 1

    elif cipher_name == "english":  # Simple * 6
        for i, char in enumerate("abcdefghijklmnopqrstuvwxyz"):
            mapping[char] = (i + 1) * 6

    elif cipher_name == "jewish":
        # Approximate Latin/Hebrew mapping matching your V=700 example
        # A-I=1-9, K-L=10-20, M=30, N=40, O=50, P=60, Q=70, R=80, S=90, T=100
        # U=200, X=300, Y=400, Z=500, J=600, V=700, H=800, W=900 (Variant dependent)
        values = {
            "a": 1,
            "b": 2,
            "c": 3,
            "d": 4,
            "e": 5,
            "f": 6,
            "g": 7,
            "h": 8,
            "i": 9,
            "k": 10,
            "l": 20,
            "m": 30,
            "n": 40,
            "o": 50,
            "p": 60,
            "q": 70,
            "r": 80,
            "s": 90,
            "t": 100,
            "u": 200,
            "x": 300,
            "y": 400,
            "z": 500,
            "j": 600,
            "v": 700,
            "w": 900,
        }
        mapping = values

    else:
        # Fallback to Simple
        return get_cipher_map("simple")

    return mapping


def calculate_gematria(word, mapping):
    total = 0
    for char in word.lower():
        if char in mapping:
            total += mapping[char]
    return total


def generate_combinations(target, mapping, max_results=300):
    """
    Generates letter combinations that sum to the target value.
    Constraints:
    - Max 3 identical letters total.
    - Max 2 identical letters consecutive.
    Preferences:
    - Prefer 0 identical letters consecutive (perfect interleaving).
    - Prefer higher letter variety (unique characters).
    """
    # Invert mapping: value -> list of chars
    val_to_chars = {}
    for char, val in mapping.items():
        if val not in val_to_chars:
            val_to_chars[val] = []
        val_to_chars[val].append(char)

    sorted_vals = sorted(val_to_chars.keys(), reverse=True)
    
    candidates = [] 
    LIMIT_CANDIDATES = 50000
    
    VOWELS = set("aeiouy")

    def get_char_type(c):
        return 1 if c in VOWELS else 0

    def arrange_wordlike(chars):
        """
        Arranges characters to maximize word-likeness (alternating Vowels/Consonants).
        Also enforces hard constraints (Max 2 consecutively identical).
        
        Returns (best_string, score)
        Score is tuple: (TransitionsCount, InterleavingScore)
        """
        n = len(chars)
        counts = collections.Counter(chars)
        
        best_s = None
        # Score metric: (ValidConstraint, Transitions, UniqueChars)
        # Actually we compute transitions here, return it, and sort later.
        best_transitions = -1
        
        l = list(chars)
        rng = random.Random(sum(ord(c) for c in chars)) 
        
        # Try up to 50 shuffles to find best "word"
        for _ in range(50):
            rng.shuffle(l)
            s = "".join(l)
            
            # 1. Check Hard Constraints
            max_consecutive = 0
            current_consecutive = 1
            for i in range(1, len(s)):
                if s[i] == s[i-1]:
                    current_consecutive += 1
                else:
                    max_consecutive = max(max_consecutive, current_consecutive)
                    current_consecutive = 1
            max_consecutive = max(max_consecutive, current_consecutive)
            
            if max_consecutive >= 3:
                continue # Invalid
            
            # 2. Calculate Word-Likeness (V-C Transitions)
            transitions = 0
            for i in range(1, len(s)):
                t1 = get_char_type(s[i-1])
                t2 = get_char_type(s[i])
                if t1 != t2:
                    transitions += 1
            
            if transitions > best_transitions:
                best_transitions = transitions
                best_s = s
        
        if best_s is None:
             return None, -1
             
        return best_s, best_transitions

    results_data = [] # List of (sort_key, string)

    def backtrack(remaining, current_path, start_index):
        if len(candidates) >= LIMIT_CANDIDATES:
            return

        if remaining == 0:
            val_counts = collections.Counter(current_path)
            parts = []
            for v in current_path:
                parts.append(val_to_chars[v][0])
            
            char_counts = collections.Counter(parts)
            if any(c > 3 for c in char_counts.values()):
                return

            candidates.append(parts)
            return

        if remaining < 0:
            return

        for i in range(start_index, len(sorted_vals)):
            val = sorted_vals[i]
            if val > remaining:
                continue 

            if current_path.count(val) >= 3:
                continue

            backtrack(remaining - val, current_path + [val], i)

    backtrack(target, [], 0)
    
    # Process candidates
    for parts in candidates:
        s, transitions = arrange_wordlike(parts)
        if s:
            # Sort Key Priorities:
            # 1. Length (ASC) - "as little letters as possible"
            # 2. Word-Likeness (Transitions Ratio) (DESC)
            # 3. Variety (Unique Chars) (DESC)
            
            length = len(s)
            variety = len(set(s))
            
            # Avoid division by zero
            transitions_ratio = transitions / (length - 1) if length > 1 else 0
            
            # Tuple for sorting
            # (Length ASC, Ratio DESC, Variety DESC)
            # We use negation for DESC fields
            results_data.append( ( (length, -transitions_ratio, -variety), s ) )
            
    # Sort
    results_data.sort(key=lambda x: x[0])
    
    return [x[1] for x in results_data[:max_results]]


def load_words():
    # Try standard unix dictionary
    try:
        with open("/usr/share/dict/words", "r") as f:
            return [line.strip() for line in f]
    except FileNotFoundError:
        print("Dictionary not found at /usr/share/dict/words. Using small sample.")
        return ["hello", "world", "gematria", "code", "lisp", "python", "magic"]


def main():
    parser = argparse.ArgumentParser(description="Gematria Reverse Lookup")
    parser.add_argument(
        "target", type=int, help="The target number to find matches for"
    )
    parser.add_argument(
        "--cipher",
        type=str,
        default="simple",
        choices=SUPPORTED_CIPHERS,
        help="The gematria cipher to use",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Output letter combinations even if words are found",
    )

    args = parser.parse_args()

    mapping = get_cipher_map(args.cipher)
    words = load_words()

    print(f"Searching for words summing to {args.target} using {args.cipher} cipher...")
    print("-" * 40)

    found_words = []
    for word in words:
        if calculate_gematria(word, mapping) == args.target:
            found_words.append(word)

    # Output Words
    if found_words:
        print(f"Words: {', '.join(found_words)}")
    else:
        print("Words: None")

    # Output Combinations
    if not found_words or args.all:
        # Heuristic: only try to generate combinations for reasonably small numbers
        if args.target <= 1000:
            # print(f"Generating letter combinations summing to {args.target}...") # Reduced verbosity as per single-line request implied? 
            # User said "produce all output in two groups -- words and letter combos"
            # I will keep it clean.
            combinations = generate_combinations(args.target, mapping, max_results=300)
            if combinations:
                print(f"Combinations: {', '.join(combinations)}")
            else:
                print("Combinations: None")
        else:
            print("Combinations: (Target too high to auto-generate)")


if __name__ == "__main__":
    main()
