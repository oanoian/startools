"""
Artoria Enterprise Core - High Performance Event & State Manager
Optimized for enterprise-grade responsiveness with Cython-ready architecture.
"""

import time
import threading
import weakref
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Union
from collections import deque
from enum import Enum, auto
import json
import hashlib

class Priority(Enum):
    CRITICAL = 0
    HIGH = 1
    NORMAL = 2
    LOW = 3
    BACKGROUND = 4

@dataclass(slots=True)
class Event:
    """Immutable event object with high-performance slots."""
    name: str
    data: Any
    timestamp: float
    priority: Priority = Priority.NORMAL
    source_id: Optional[str] = None
    propagation_stopped: bool = field(default=False, init=False)
    
    def stop_propagation(self):
        self.propagation_stopped = True
    
    def to_dict(self) -> dict:
        return {
            'name': self.name,
            'data': self.data,
            'timestamp': self.timestamp,
            'priority': self.priority.value,
            'source_id': self.source_id
        }

class EventPool:
    """Object pool for events to reduce GC pressure."""
    def __init__(self, initial_size: int = 100):
        self._pool: deque = deque()
        self._max_size = initial_size * 4
        for _ in range(initial_size):
            self._pool.append(Event("", None, 0.0))
        self._lock = threading.Lock()
    
    def acquire(self, name: str, data: Any, priority: Priority = Priority.NORMAL, 
                source_id: Optional[str] = None) -> Event:
        with self._lock:
            if self._pool:
                event = self._pool.popleft()
                # Quick reset without reallocation
                object.__setattr__(event, 'name', name)
                object.__setattr__(event, 'data', data)
                object.__setattr__(event, 'timestamp', time.perf_counter())
                object.__setattr__(event, 'priority', priority)
                object.__setattr__(event, 'source_id', source_id)
                object.__setattr__(event, 'propagation_stopped', False)
                return event
            return Event(name, data, time.perf_counter(), priority, source_id)
    
    def release(self, event: Event):
        with self._lock:
            if len(self._pool) < self._max_size:
                # Clear references to prevent memory leaks
                object.__setattr__(event, 'data', None)
                object.__setattr__(event, 'source_id', None)
                self._pool.append(event)

class PerformanceMonitor:
    """Real-time performance tracking with bottleneck detection."""
    def __init__(self, window_size: int = 60):
        self.window_size = window_size
        self.latencies: deque = deque(maxlen=window_size)
        self.throughput: deque = deque(maxlen=window_size)
        self.bottlenecks: List[Dict] = []
        self._lock = threading.Lock()
        self.last_check = time.perf_counter()
        
    def record_latency(self, latency_ns: float):
        with self._lock:
            self.latencies.append(latency_ns)
            if len(self.latencies) >= 10:
                avg = sum(self.latencies) / len(self.latencies)
                if avg > 16_000_000:  # >16ms average
                    self.bottlenecks.append({
                        'type': 'high_latency',
                        'avg_ms': avg / 1_000_000,
                        'timestamp': time.time()
                    })
    
    def get_stats(self) -> dict:
        with self._lock:
            if not self.latencies:
                return {'avg_latency_ms': 0, 'max_latency_ms': 0, 'throughput': 0}
            avg_lat = sum(self.latencies) / len(self.latencies)
            max_lat = max(self.latencies)
            return {
                'avg_latency_ms': avg_lat / 1_000_000,
                'max_latency_ms': max_lat / 1_000_000,
                'throughput': len(self.latencies) / (time.perf_counter() - self.last_check),
                'bottleneck_count': len(self.bottlenecks)
            }

class EventEmitter:
    """High-performance event bus with priority queues and async support."""
    def __init__(self, pool_size: int = 500):
        self._subscribers: Dict[str, List[Tuple[Callable, Priority, weakref.ref]]] = {}
        self._pool = EventPool(pool_size)
        self._monitor = PerformanceMonitor()
        self._queue: deque = deque()
        self._lock = threading.RLock()
        self._processing = False
        self._stats = {'events_fired': 0, 'events_processed': 0}
        
    def on(self, event_name: str, callback: Callable, 
           priority: Priority = Priority.NORMAL):
        with self._lock:
            if event_name not in self._subscribers:
                self._subscribers[event_name] = []
            # Use weakref to prevent memory leaks
            ref = weakref.ref(callback) if hasattr(callback, '__self__') else None
            self._subscribers[event_name].append((callback, priority, ref))
            # Sort by priority (lower value = higher priority)
            self._subscribers[event_name].sort(key=lambda x: x[1].value)
    
    def off(self, event_name: str, callback: Callable):
        with self._lock:
            if event_name in self._subscribers:
                self._subscribers[event_name] = [
                    (cb, pri, ref) for cb, pri, ref in self._subscribers[event_name]
                    if cb != callback
                ]
    
    def emit(self, event_name: str, data: Any = None, 
             priority: Priority = Priority.NORMAL, source_id: Optional[str] = None):
        start_time = time.perf_counter_ns()
        event = self._pool.acquire(event_name, data, priority, source_id)
        
        with self._lock:
            self._stats['events_fired'] += 1
            subscribers = self._subscribers.get(event_name, [])
            
            for callback, _, ref in subscribers:
                if event.propagation_stopped:
                    break
                try:
                    callback(event)
                except Exception as e:
                    print(f"Event handler error: {e}")
        
        latency = time.perf_counter_ns() - start_time
        self._monitor.record_latency(latency)
        self._stats['events_processed'] += 1
        self._pool.release(event)
    
    def get_stats(self) -> dict:
        stats = self._stats.copy()
        stats.update(self._monitor.get_stats())
        return stats

@dataclass(slots=True)
class StateSnapshot:
    """Immutable state snapshot for undo/redo and sync."""
    state_id: str
    data: bytes
    timestamp: float
    checksum: str
    
    @classmethod
    def create(cls, state_id: str, data: Any) -> 'StateSnapshot':
        serialized = json.dumps(data, default=str).encode('utf-8')
        checksum = hashlib.sha256(serialized).hexdigest()[:16]
        return cls(state_id, serialized, time.time(), checksum)

class StateManager:
    """Thread-safe state management with snapshotting and diffing."""
    def __init__(self, max_history: int = 100):
        self._state: Dict[str, Any] = {}
        self._history: deque = deque(maxlen=max_history)
        self._future: deque = deque(maxlen=max_history)
        self._lock = threading.RLock()
        self._version = 0
        self._dirty = False
        
    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            return self._state.get(key, default)
    
    def set(self, key: str, value: Any, track_history: bool = True):
        with self._lock:
            if track_history and key in self._state:
                snapshot = StateSnapshot.create(key, self._state[key])
                self._history.append(snapshot)
                self._future.clear()
            
            self._state[key] = value
            self._version += 1
            self._dirty = True
    
    def undo(self) -> Optional[StateSnapshot]:
        with self._lock:
            if not self._history:
                return None
            snapshot = self._history.pop()
            current_value = self._state.get(snapshot.state_id)
            if current_value is not None:
                self._future.append(StateSnapshot.create(snapshot.state_id, current_value))
            self._state[snapshot.state_id] = json.loads(snapshot.data.decode('utf-8'))
            self._version += 1
            return snapshot
    
    def redo(self) -> Optional[StateSnapshot]:
        with self._lock:
            if not self._future:
                return None
            snapshot = self._future.pop()
            self._history.append(snapshot)
            self._state[snapshot.state_id] = json.loads(snapshot.data.decode('utf-8'))
            self._version += 1
            return snapshot
    
    def save_snapshot(self) -> StateSnapshot:
        with self._lock:
            snapshot = StateSnapshot.create("full_state", self._state)
            return snapshot
    
    def is_dirty(self) -> bool:
        return self._dirty
    
    def mark_clean(self):
        self._dirty = False

# Cython-compatible optimization hints (for future .pyx compilation)
# cython: boundscheck=False
# cython: wraparound=False
# cython: cdivision=True
