class Node:
    def __init__(self, data):
        self.data = data
        self.next = None
        self.prev= None


class Stack:
    
    def __init__(self):
        self._top = None
        self._size = 0

    def push(self, item):
        node = Node(item)
        node.next = self._top
        self._top = node
        self._size += 1

    def pop(self):
        if not self._top:
            raise IndexError("pop from an empty Stack")
        data = self._top.data
        self._top = self._top.next
        self._size -= 1
        return data

    def peek(self):
        return self._top.data if self._top else None

    def is_empty(self):
        return self._size == 0

    def size(self):
        return self._size

    def clear(self):
        self._top = None
        self._size = 0

    def to_list(self):
        items, curr = [], self._top
        while curr:
            items.append(curr.data)
            curr = curr.next
        return items[::-1]

    def __len__(self):
        return self._size

    def __repr__(self):
        return f"Stack(bottom->top={self.to_list()})"


class Queue:
    
    def __init__(self):
        self._head = self._tail = None
        self._size = 0

    def enqueue(self, item):
        node = Node(item)
        if not self._tail:
            self._head = self._tail = node
        else:
            self._tail.next = node
            self._tail = node
        self._size += 1

    def dequeue(self):
        if not self._head:
            raise IndexError("dequeue from an empty Queue")
        data = self._head.data
        self._head = self._head.next
        if not self._head:
            self._tail = None
        self._size -= 1
        return data

    def front(self):
        return self._head.data if self._head else None

    def is_empty(self):
        return self._size == 0

    def size(self):
        return self._size

    def clear(self):
        self._head = self._tail = None
        self._size = 0

    def to_list(self):
        items, curr = [], self._head
        while curr:
            items.append(curr.data)
            curr = curr.next
        return items

    def __len__(self):
        return self._size

    def __repr__(self):
        return f"Queue(front->back={self.to_list()})"


class LinkedList:
    
    def __init__(self):
        self._head = self._tail = None
        self._size = 0

    def append(self, item):
        node = Node(item)
        if not self._tail:
            self._head = self._tail = node
        else:
            node.prev = self._tail
            self._tail.next = node
            self._tail = node
        self._size += 1

    def remove_last(self):
        if not self._tail:
            raise IndexError("remove_last from an empty LinkedList")
        data = self._tail.data
        self._tail = self._tail.prev
        if not self._tail:
            self._head = None
        else:
            self._tail.next = None
        self._size -= 1
        return data

    def get_last(self):
        return self._tail.data if self._tail else None

    def get_first(self):
        return self._head.data if self._head else None

    def get_at(self, index):
        if index < 0 or index >= self._size:
            raise IndexError("LinkedList index out of range")
        curr = self._head
        for _ in range(index):
            curr = curr.next
        return curr.data

    def is_empty(self):
        return self._size == 0

    def size(self):
        return self._size

    def clear(self):
        self._head = self._tail = None
        self._size = 0

    def traverse(self):
        curr = self._head
        while curr:
            yield curr.data
            curr = curr.next

    def to_list(self):
        return list(self.traverse())

    def split_off(self, index):
        if index < 0 or index >= self._size:
            raise IndexError("split_off index out of range")
        cut = self._head
        for _ in range(index):
            cut = cut.next
        removed, curr = [], cut
        while curr:
            removed.append(curr.data)
            curr = curr.next
        new_tail = cut.prev
        if not new_tail:
            self._head = self._tail = None
        else:
            new_tail.next = None
            self._tail = new_tail
        cut.prev = None
        self._size = index
        return removed

    def extend(self, items):
        for item in items:
            self.append(item)

    def __len__(self):
        return self._size

    def __repr__(self):
        return f"LinkedList({self.to_list()})"
