# Knit Visualizer


Before running the visualizer, ensure you have Knit installed!
If you have not installed it, refer to the README.md user guide.

Commits are nodes, branch refs are pointer labels, click a node for its details.
React (Vite) frontend + FastAPI backend that reads a Knit repo through your own `repo.py`.

Note that the visualizer requires that you make a Knit repository.

## Run
    pip install -r server/requirements.txt
    
    $env:KNIT_REPO = "C:\path\to\your\knit\repo"
    
    uvicorn server.main:app --reload --port 8000

    
    Inside another terminal, run:

    cd web && npm install && npm run dev      # http://localhost:5173

The graph reloads when the window regains focus (or press Refresh).
