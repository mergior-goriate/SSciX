#![forbid(unsafe_code)]

#[path = "../../kernel.rs"]
mod kernel;

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::PyBytes;

#[pyfunction]
fn summarize(py: Python<'_>, input: &Bound<'_, PyBytes>) -> PyResult<kernel::Summary> {
    let bytes = input.as_bytes();
    // The Python argument remains alive for the call and its bytes are immutable.
    py.allow_threads(|| kernel::summarize(bytes)).map_err(PyValueError::new_err)
}

#[pyfunction]
fn summarize_attached(input: &Bound<'_, PyBytes>) -> PyResult<kernel::Summary> {
    kernel::summarize(input.as_bytes()).map_err(PyValueError::new_err)
}

#[pyfunction]
fn input_length(input: &Bound<'_, PyBytes>) -> usize {
    input.as_bytes().len()
}

#[pymodule]
fn sscix_medicoes_native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(summarize, module)?)?;
    module.add_function(wrap_pyfunction!(summarize_attached, module)?)?;
    module.add_function(wrap_pyfunction!(input_length, module)?)?;
    Ok(())
}
