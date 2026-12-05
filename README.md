# TB Screening Decision Tool

This started as a CS1101 course exercise, where we turned a TB screening flowchart for children into code. Later I rebuilt it on my own to make it complete, tested and easier to use.

You enter a child's age, HIV or symptom status, TB history and any test results. The tool tells you which test to do next, or the final outcome, and highlights the path on the flowchart.

![App](docs/app_single_patient.png)

## What I did

- Wrote the decision logic as one Python function that covers every path in the flowchart.
- Redrew the flowchart so that decisions are diamonds, the three risk groups are separate, and no step is repeated.
- Made a Jupyter notebook with worked examples and an interactive version using ipywidgets.
- Built a small Streamlit app that can also run a whole CSV of patients at once.
- Wrote 47 pytest tests, one for each branch, plus checks for missing results and bad input.

## Results

- All 47 tests pass.
- On 300 synthetic patients, the tool gave 7 Class A TB results, 278 "no further testing" results, and 15 patients still waiting for a test.

![Flowchart](docs/flowchart_example.png)

## Tools

Python, pandas, matplotlib, Jupyter, ipywidgets, Streamlit, pytest

## How to run

```
pip install -r requirements.txt
pytest
streamlit run app.py
```

You can also run `python tb_screening.py` for a question-by-question version in the terminal.

## Notes

- Writing a test for every branch caught a rule I had wrong at first. If a child has HIV or symptoms, the sputum test is done even when the X-ray is normal.
- The batch patients are synthetic, not real data.
- This is a learning project, not a clinical tool.
