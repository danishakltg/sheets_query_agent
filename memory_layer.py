from typing import Dict, Any, List, Optional
import time

class AgentMemoryLayer:
    """
    Memory Layer responsible for session caching and tracking interaction history.
    This acts as the "Memory Layer" in the Work IQ pattern.
    """
    def __init__(self, cache_ttl_seconds: int = 300):
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.history: List[Dict[str, Any]] = []
        self.cache_ttl = cache_ttl_seconds

    def get_cached_data(self, key: str) -> Optional[Any]:
        """Retrieves data from the cache if it hasn't expired."""
        if key in self.cache:
            entry = self.cache[key]
            if time.time() - entry["timestamp"] < self.cache_ttl:
                print(f"[Memory Layer] Cache hit for key '{key}'.")
                return entry["data"]
            else:
                print(f"[Memory Layer] Cache expired for key '{key}'.")
                del self.cache[key]
        return None

    def set_cached_data(self, key: str, data: Any):
        """Saves data to the cache with the current timestamp."""
        print(f"[Memory Layer] Caching data for key '{key}'.")
        self.cache[key] = {
            "data": data,
            "timestamp": time.time()
        }

    def add_history_entry(self, operation: str, details: str):
        """Logs an action or query in the session history."""
        entry = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "operation": operation,
            "details": details
        }
        print(f"[Memory Layer] Logging action: {operation} - {details[:60]}...")
        self.history.append(entry)

    def get_history(self) -> List[Dict[str, Any]]:
        """Returns the interaction history logs."""
        return self.history

    def clear_cache(self):
        """Clears all cached worksheet data."""
        self.cache.clear()
        print("[Memory Layer] Cache cleared.")


# Singleton helper functions to expose to the agent
_memory_layer = None

def get_memory_layer():
    global _memory_layer
    if _memory_layer is None:
        _memory_layer = AgentMemoryLayer()
    return _memory_layer


def log_agent_action(operation: str, details: str) -> str:
    """Logs an action taken by the agent into session history."""
    get_memory_layer().add_history_entry(operation, details)
    return f"Logged action '{operation}' to memory history."


def get_agent_history() -> List[Dict[str, Any]]:
    """Retrieves the history of all queries and operations executed in this session."""
    return get_memory_layer().get_history()


def clear_memory_cache() -> str:
    """Clears the cached sheets data, forcing the agent to fetch fresh data from Google Sheets."""
    get_memory_layer().clear_cache()
    return "Cache cleared successfully."
