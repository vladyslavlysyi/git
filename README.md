# PyGit 🚀

A lightweight, zero-dependency Git implementation written entirely in pure Python.

PyGit is designed with clean Domain-Driven Design (DDD) architecture and supports essential version control features, including branching, merging, and even a custom HTTP networking protocol to host your own PyGit server!

## ✨ Features

- **Zero Dependencies**: Relies exclusively on Python standard libraries (`pathlib`, `hashlib`, `zlib`, `urllib`, etc.).
- **Domain-Driven Design**: Cleanly separated layers (Core, Commands, Presentation).
- **Core Git Functionality**:
  - `init`, `add`, `commit`, `status`, `log`
  - `branch`, `checkout`, `merge`, `rebase`
  - `rm`, `mv`
  - `.gitignore` support
- **Distributed Version Control (Network)**:
  - `serve`: Spin up a local HTTP server to host your repository (`pygit serve --port 8080`).
  - `clone`, `fetch`, `push`, `pull`: Full support for remote repositories via HTTP or local filesystem paths. PyGit transfers only the missing compressed objects (deltas) over the network!

## 📦 Installation

Since PyGit has no external dependencies, you can install it globally on your system in seconds using `pip`:

```bash
# Clone or download this repository, then navigate into the folder:
cd pygit

# Install globally
pip install .
```

After installation, the `pygit` command will be available anywhere in your terminal!

## 🚀 Usage

Here's a quick guide to getting started with PyGit:

### 1. Create a Repository
```bash
mkdir my_project
cd my_project
pygit init
```

### 2. Make Commits
```bash
echo "Hello World" > hello.txt
pygit add hello.txt
pygit commit -m "First commit"
```

### 3. Branching and Merging
```bash
pygit branch feature-1
pygit checkout feature-1

echo "New Feature" > feature.txt
pygit add feature.txt
pygit commit -m "Add feature"

pygit checkout master
pygit merge feature-1
```

### 4. Hosting a Server & Networking
You can host your own repository and let others clone it over the network!

**On the Server:**
```bash
cd my_project
pygit serve --port 9876
# Server is now running on http://localhost:9876
```

**On the Client:**
```bash
pygit clone http://localhost:9876
cd my_project
# ... make changes ...
pygit commit -m "Client changes"
pygit push origin master
```

## 🛠 Architecture
PyGit is structured into clear layers:
- `pygit/core/`: Contains the domain models (`Repository`, `Commit`, `Tree`, `Blob`), filesystem abstraction (`Index`), and networking protocols (`GitIgnore`).
- `pygit/commands/`: Contains the use-cases and business logic (`commit.py`, `branching.py`, `network.py`).
- `cli.py`: The presentation layer handling `argparse` and user inputs.

## 📄 License
MIT License
