#define PY_SSIZE_T_CLEAN
#include <Python.h>

#define NPY_NO_DEPRECATED_API NPY_1_7_API_VERSION
#include <numpy/arrayobject.h>

/* Deterministic integer LCG-style mixing transform over an int64 array.
 * All arithmetic is done in unsigned 64-bit so wraparound is well defined. */
static PyObject *
transform(PyObject *self, PyObject *args)
{
    PyObject *in_obj;
    if (!PyArg_ParseTuple(args, "O", &in_obj)) {
        return NULL;
    }

    PyArrayObject *in = (PyArrayObject *)PyArray_FROM_OTF(
        in_obj, NPY_INT64, NPY_ARRAY_IN_ARRAY);
    if (in == NULL) {
        return NULL;
    }

    npy_intp n = PyArray_SIZE(in);
    npy_intp dims[1] = {n};
    PyArrayObject *out = (PyArrayObject *)PyArray_SimpleNew(1, dims, NPY_INT64);
    if (out == NULL) {
        Py_DECREF(in);
        return NULL;
    }

    const npy_int64 *x = (const npy_int64 *)PyArray_DATA(in);
    npy_int64 *y = (npy_int64 *)PyArray_DATA(out);

    npy_uint64 acc = 0x9E3779B97F4A7C15ULL;
    for (npy_intp i = 0; i < n; i++) {
        acc = acc * 6364136223846793005ULL
            + (npy_uint64)x[i] * 1442695040888963407ULL
            + 1013904223ULL;
        y[i] = (npy_int64)acc;
    }

    Py_DECREF(in);
    return (PyObject *)out;
}

static PyMethodDef core_methods[] = {
    {"transform", transform, METH_VARARGS,
     "Apply the deterministic integer mixing transform to an int64 array."},
    {NULL, NULL, 0, NULL}
};

static struct PyModuleDef core_module = {
    PyModuleDef_HEAD_INIT,
    "fastcalc._core",
    "C implementation of fastcalc transforms.",
    -1,
    core_methods
};

PyMODINIT_FUNC
PyInit__core(void)
{
    import_array();
    return PyModule_Create(&core_module);
}
