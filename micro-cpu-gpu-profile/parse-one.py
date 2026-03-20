import pandas as pd
import uuid

def create_tmp_file(fname):
    f = open(fname, 'r')
    lines = f.readlines()
    f.close()

    i = 0

    while i < len(lines):
        if lines[i].startswith('Profile Time'):
            break
        i += 1
    
    new_lines = lines[i+2:]

    tmp_fname = f"/tmp/{uuid.uuid4().hex}.csv"
    print(f"Creating temporary file: {tmp_fname}")
    with open(tmp_fname, 'w') as tmp_file:
        tmp_file.writelines(new_lines)
    return tmp_fname

def select_nonzero_columns(df):
    return df.loc[:, (df != 0).any(axis=0)]

def parse_single_file(fname):

    fname = create_tmp_file(fname)
    df = pd.read_csv(fname)
    columns = list(df.columns.values)
    # print(list(df.columns.values))
    # print('\n\n\n')
    for column in df.columns[1:]:
        cur_col_avg = df[column].mean()
        if cur_col_avg > 0.1:
            print(column, df[column].mean())
    # print(df)

for fname in ['node0-2GiB.csv']:
# for fname in ['node0-2GiB.csv', 'node1-2GiB.csv', 'node2-2GiB.csv']:
    parse_single_file(fname)
